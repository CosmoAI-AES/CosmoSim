/* (C) 2022-26: Hans Georg Schaathun <georg@schaathun.net> */

/* The Source represents the distant galaxy which is seen through the
 * gravitational lens.  The Source class is an abstract class.
 * Subclasses need to override `drawSource()`.
 */

#include "cosmosim/Source.h"
#include "simaux.h"

#include <omp.h>

Source::~Source() {
   if (DEBUG>1) std::cout << "[Source] Destructor " << this->idString() << std::endl ;
}
Source::Source(int sz) :
        size(sz)
{ 
   drawn = 0 ;
   imgApparent = cv::Mat(size, size, CV_8UC1, cv::Scalar(0, 0, 0)) ;
   if (DEBUG>1) std::cout << "[Source] Constructor "
                          << this->idString() << std::endl ;
}
Source::Source() : Source(512) {}

std::string Source::idString() {
   return "Source (Superclass)" ;
};

/* Getters for the images */
cv::Mat Source::getImage() { 
   if (DEBUG) std::cout << "[Source::getImage()]\n" << std::flush ;
   if ( ! drawn ) {
      drawParallel( imgApparent ) ;
      drawn = 1 ;
   }
   return imgApparent ; 
}

/* drawParallel() split the image into chunks to draw it in parallel
 * using drawSource().  Each of the n = omp_get_max_threads() chunks
 * covers ceil(rows/n) rows, the last clamped at the image bottom,
 * so the full image is drawn for any thread count - the bottom rows
 * included even when rows is not divisible by the chunk count
 * (issue #279; the old integer-division partition left them
 * undrawn).  A team smaller than n simply takes several chunks
 * each under schedule(static), so no row is ever skipped. */
void Source::drawParallel(cv::Mat& dst){
    int n = omp_get_max_threads() ;
    int rng1 = ( dst.rows + n - 1 ) / n ;
    #pragma omp parallel for schedule(static)
    for ( int i = 0; i < n; i++ ) {
        int begin = rng1 * i ;
        int end = begin + rng1 ;
        if ( end > dst.rows ) end = dst.rows ;
        this->drawSource( begin, end, dst ) ;
    }
}

void Source::drawSource(int begin, int end, cv::Mat& dst) {
      throw NotImplemented() ;
}
