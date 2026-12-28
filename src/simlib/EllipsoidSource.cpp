/* (C) 2022: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Simulator.h"
#include "sersic.h"
#include <omp.h>
#include <stdexcept>

EllipsoidSource::EllipsoidSource( int sz, double sig1, double sig2, double thet, LightProfileSpec lightprf, double luminosity, double nsersic) :
        sigma1(sig1),
        sigma2(sig2),
        theta(thet),
        lightprofile(lightprf),
        luminosity(luminosity),
        n_sersic(nsersic),
        Source::Source(sz)
{ if (DEBUG) std::cout << "[EllipsoidSource] sz=" << sz
                       << "; sigma1=" << sig1
                       << "; sigma2=" << sig2
                       << "; theta=" << thet
                       << "; lightprf=" << lightprf
		       << std::endl ;
}
EllipsoidSource::EllipsoidSource( int sz, double sig1, double sig2, double thet, LightProfileSpec lightprf) :
        sigma1(sig1),
        sigma2(sig2),
        theta(thet),
        lightprofile(lightprf),
        luminosity(15),
        n_sersic(4),
        Source::Source(sz)
{ if (DEBUG) std::cout << "[EllipsoidSource] sz=" << sz
                       << "; sigma1=" << sig1
                       << "; sigma2=" << sig2
                       << "; theta=" << thet
                       << "; luminosity=" << luminosity
                       << "; n_sersic=" << n_sersic
                       << "; lightprf=" << lightprf
		       << std::endl ;
}

std::string EllipsoidSource::idString() {
   return "Ellipsoid  Source" ;
};

/* Draw the source image.  The sourceSize is interpreted as the standard deviation in a Sersic or Gaussian distribution */
void EllipsoidSource::drawSource(int begin, int end, cv::Mat& dst) {
    for (int row = begin; row < end; row++) {
        for (int col = 0; col < dst.cols; col++) {
            int x = col - dst.cols/2;
            int y = row - dst.rows/2;
            if (lightprofile == LightProfileSpec::CSIM_LIGHT_GAUSSIAN) {
              auto value = (uchar) round (
		    255 * exp( 0.5*(-(x*x)/(sigma1*sigma1) 
			  - (y*y)/(sigma2*sigma2) ) ) );
              dst.at<uchar>(row, col) = value;
            } else if (lightprofile == LightProfileSpec::CSIM_LIGHT_SERSIC) {
	      dst.at<uchar>(row, col) =
                   sersic( n_sersic, luminosity, sigma1, sigma2, x, y ) ;
            }  else {
	       throw std::runtime_error( "Unknown light profile." );
	    }
        }
    }
}

/* drawParallel() split the image into chunks to draw it in parallel
 * using drawSource().  Each of the n = omp_get_max_threads() chunks
 * covers ceil(rows/n) rows, the last clamped at the image bottom,
 * so the full image is drawn for any thread count - the bottom rows
 * included even when rows is not divisible by the chunk count
 * (issue #279; the old integer-division partition left them
 * undrawn).  A team smaller than n simply takes several chunks
 * each under schedule(static), so no row is ever skipped. */
void EllipsoidSource::drawParallel(cv::Mat& dst){
    int n = omp_get_max_threads() ;
    int rng1 = ( dst.rows + n - 1 ) / n ;
    #pragma omp parallel for schedule(static)
    for ( int i = 0; i < n; i++ ) {
        int begin = rng1 * i ;
        int end = begin + rng1 ;
        if ( end > dst.rows ) end = dst.rows ;
        this->drawSource( begin, end, dst ) ;
    }
    cv::Mat rot = cv::getRotationMatrix2D( cv::Point(dst.rows/2, dst.cols/2), theta*180/PI, 1);
    cv::warpAffine(dst, dst, rot, dst.size());    // crop distorted image
}

