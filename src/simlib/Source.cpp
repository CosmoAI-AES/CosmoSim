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

/* drawParallel() draws the source image through the drawSource()
 * hook, which owns its parallelism: each implementation runs its
 * row loop under '#pragma omp parallel for schedule(static)' over
 * the full image - the runtime owns the partition (ceil+clamp by
 * construction, so the bottom rows are drawn for any thread
 * count, issue #279) and a team smaller than
 * omp_get_max_threads() simply shares the rows. */
void Source::drawParallel(cv::Mat& dst){
    drawSource( dst ) ;
}

void Source::drawSource(cv::Mat& dst) {
      throw NotImplemented() ;
}
