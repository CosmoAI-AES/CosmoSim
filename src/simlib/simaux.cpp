/* (C) 2023: Hans Georg Schaathun <georg@schaathun.net> */

#include "simaux.h"

using namespace cv ;

// Add some lines to the image for reference
void refLines(cv::Mat& target) {
    int rsize = target.rows;
    int csize = target.cols;
    cv::line( target, cv::Point( 0, csize /2 ),
                      cv::Point( rsize, csize /2 ),
                      {60, 60, 60},
                      1 ) ;
    cv::line( target, cv::Point( rsize/2-1, 0 ),
                      cv::Point( rsize/2-1, csize ),
                      {60, 60, 60},
                      1 ) ;
    cv::line( target, cv::Point( 0, csize-1 ),
                      cv::Point( rsize, csize-1 ),
                      {255, 255, 255},
                      1 ) ;
    cv::line( target, cv::Point( rsize-1, 0 ),
                      cv::Point( rsize-1, csize ),
                      {255, 255, 255},
                      1 ) ;
    cv::line( target, cv::Point( 0, 0 ),
                      cv::Point( rsize, 0 ),
                      {255, 255, 255},
                      1 ) ;
    cv::line( target, cv::Point( 0, 0 ),
                      cv::Point( 0, csize ),
                      {255, 255, 255},
                      1 ) ;
}

/* Calculate n! (n factorial) */
double factorial_(unsigned int n){
    double a = 1.0;
    for (int i = 2; i <= n; i++){
        a *= i;
    }
    return a;
}

/* Notes on the Sobel filters below.
 * - Sobel() does not normalise the filter by default, hence
 *   the scaling factor of 1.0/8.
 * - The maps are stored in the natural image orientation (cf.
 *   simaux.h): the columns run along the physical x direction and
 *   the rows along the physical -y direction; the first output is
 *   d(psi)/dx and the second d(psi)/dy, with the scales
 *   compensating the Sobel normalisation and the mirroring.
 * - Sobel() is a separable filter that applies its horizontal
 *   and vertical passes in a fixed order.  Historically the maps
 *   were stored transposed, so the passes ran in the opposite
 *   order; the high-order Roulette amplitudes are cancellation-
 *   noise dominated (issue #262) and reordering the passes shifts
 *   their noise floor (the sampled-vs-roulette validation fails
 *   by 10%, cf. PR #307).  The filters are therefore applied to a
 *   transposed copy, exactly as before the storage change, and
 *   the outputs transposed back: the results are bit for bit
 *   those of the historical pipeline.  The transposes are pure
 *   data movement, negligible next to the filtering itself.
 */

void gradient(cv::InputArray src, cv::OutputArray outdX, cv::OutputArray outdY) {
   cv::Mat srcT, tmpX, tmpY ;
   cv::transpose( src.getMat(), srcT ) ;
   Sobel(srcT, tmpX, CV_64F, 0, 1, 3, 1.0/8 ) ;
   Sobel(srcT, tmpY, CV_64F, 1, 0, 3, -1.0/8 ) ;
   cv::transpose( tmpX, outdX.getMatRef() ) ;
   cv::transpose( tmpY, outdY.getMatRef() ) ;
   // Sobel(src, out, ddepth, 1, 0, ksize, scale, delta, BORDER_DEFAULT);
   // Sobel(src, out, ddepth, 0, 1, ksize, scale, delta, BORDER_DEFAULT);
}

cv::Point2d imageCoordinate( cv::Point2d pt, cv::Mat im ) {
   double ncols=im.cols, nrows=im.rows ;
   return cv::Point2d( nrows/2 - pt.y, pt.x + ncols/2 ) ;
}
cv::Point roundPixel( cv::Point2d pt ) {
   return cv::Point( cvRound( pt.x ), cvRound( pt.y ) ) ;
}
/* The 2x2 pixel neighbourhood and the weights of a bilinear
 * sample at the fractional image co-ordinates rc, the neighbour
 * beyond the edge replicating the edge pixel. */
static void bilinearWeights( cv::Mat const & m, cv::Point2d rc,
      int &x0, int &x1, int &y0, int &y1, double &fx, double &fy ) {
   x0 = cvFloor( rc.x ) ; y0 = cvFloor( rc.y ) ;
   x1 = x0 + 1 ; y1 = y0 + 1 ;
   if ( x0 < 0 ) x0 = 0 ;
   if ( y0 < 0 ) y0 = 0 ;
   if ( x1 >= m.rows ) x1 = m.rows - 1 ;
   if ( y1 >= m.cols ) y1 = m.cols - 1 ;
   fx = rc.x - cvFloor( rc.x ) ; fy = rc.y - cvFloor( rc.y ) ;
}
uchar bilinearSample( cv::Mat const & m, cv::Point2d rc ) {
   int x0, x1, y0, y1 ; double fx, fy ;
   bilinearWeights( m, rc, x0, x1, y0, y1, fx, fy ) ;
   double v = ( m.at<uchar>(x0,y0)*(1.0-fy) + m.at<uchar>(x0,y1)*fy )*(1.0-fx)
            + ( m.at<uchar>(x1,y0)*(1.0-fy) + m.at<uchar>(x1,y1)*fy )*fx ;
   return saturate_cast<uchar>( v ) ;
}
cv::Vec3b bilinearSampleColour( cv::Mat const & m, cv::Point2d rc ) {
   int x0, x1, y0, y1 ; double fx, fy ;
   bilinearWeights( m, rc, x0, x1, y0, y1, fx, fy ) ;
   cv::Vec3d v =
        ( cv::Vec3d(m.at<cv::Vec3b>(x0,y0))*(1.0-fy)
        + cv::Vec3d(m.at<cv::Vec3b>(x0,y1))*fy )*(1.0-fx)
      + ( cv::Vec3d(m.at<cv::Vec3b>(x1,y0))*(1.0-fy)
        + cv::Vec3d(m.at<cv::Vec3b>(x1,y1))*fy )*fx ;
   return cv::Vec3b( saturate_cast<uchar>(v[0]),
                     saturate_cast<uchar>(v[1]),
                     saturate_cast<uchar>(v[2]) ) ;
}
double bilinearValue( cv::Mat const & m, cv::Point2d rc ) {
   int x0, x1, y0, y1 ; double fx, fy ;
   bilinearWeights( m, rc, x0, x1, y0, y1, fx, fy ) ;
   return ( m.at<double>(x0,y0)*(1.0-fy) + m.at<double>(x0,y1)*fy )*(1.0-fx)
        + ( m.at<double>(x1,y0)*(1.0-fy) + m.at<double>(x1,y1)*fy )*fx ;
}
cv::Point2d pointCoordinate( cv::Point2d pt, cv::Mat im ) {
   double ncols=im.cols, nrows=im.rows ;
   return cv::Point2d( pt.y - ncols/2, nrows/2 - pt.x ) ;
}

const char * NotImplemented::what () {
       return "Function not implemented" ;
};
const char * NotSupported::what () {
       return "Function not supported in this context" ;
};

