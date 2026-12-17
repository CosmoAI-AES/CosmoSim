/* (C) 2024: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Source.h"

SourceConstellation::~SourceConstellation() { 
   std::cout << "SourceConstellation::destructor]] does nothing\n" ;
   /*
   for ( int i=0 ; i<nsrc ; ++i ) {
      std::cout << "SourceConstellation::destructor]] " << i << "\n" ;
      delete src[i] ;
   }
   std::cout << "SourceConstellation::destructor]] terminates\n" ;
   */
}

void SourceConstellation::addSource( Source *l, double x, double y ) {
   std::cout << "SourceConstellation::addSource]] " << cv::Point2d(x,y) << "\n" ;
   this->xshift[this->nsrc] = x ;
   this->yshift[this->nsrc] = y ;
   this->src[this->nsrc++] = l ;
   std::cout << "SourceConstellation::addSource]] returns\n" ;
}
void SourceConstellation::drawParallel(cv::Mat& dst){
   std::cout << "SourceConstellation::drawParallel]]\n" ;
    /* Colour members (e.g. ImageSource, TriangleSource) have to be
     * reconciled with the raster type.  If any member is colour,
     * promote dst to colour so no information is lost; members with
     * a different channel count are converted to match dst. */
    bool colour = false ;
    for ( int i=0 ; i<nsrc ; ++i ) {
       if ( 3 == src[i]->getImage().channels() ) colour = true ;
    }
    if ( colour && 1 == dst.channels() ) {
       cv::Mat conv ;
       cv::cvtColor( dst, conv, cv::COLOR_GRAY2BGR ) ;
       dst = conv ;
    }
    for ( int i=0 ; i<nsrc ; ++i ) {
       std::cout << "SourceConstellation::drawParallel]] Constituent source no. "
          << i << "\n" ;
       /* Planar co-ordinates have the second axis pointing up, while
        * image rows count down from the top; hence the shift in the
        * row direction is -y (cf. imageCoordinate() in simaux.cpp). */
       cv::Mat tr = (cv::Mat_<double>(2,3) << 1, 0, xshift[i], 0, 1, -yshift[i]);
       std::cout << "SourceConstellation::drawParallel]] " << src << "\n" ;
       cv::Mat s = src[i]->getImage() ;
       std::cout << "SourceConstellation::drawParallel]] getImage() from constituent source has returned.\n" ;
       cv::Mat tmp = cv::Mat::zeros(s.size(), s.type());
       cv::warpAffine(s, tmp, tr, s.size()) ;
       if ( tmp.channels() != dst.channels() ) {
          cv::Mat conv ;
          if ( 3 == dst.channels() ) {
             cv::cvtColor( tmp, conv, cv::COLOR_GRAY2BGR ) ;
          } else {
             cv::cvtColor( tmp, conv, cv::COLOR_BGR2GRAY ) ;
          }
          tmp = conv ;
       }
       cv::add( dst, tmp, dst ) ;
    }
   std::cout << "SourceConstellation::drawParallel]] returns\n" ;
}
