/* (C) 2023: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Lens.h"
#include "simaux.h"

std::string SIS::idString() {
   return "SIS" ;
};


cv::Point2d SIS::getXi( cv::Point2d eta ) {
   cv::Point2d r = eta + cv::Point2d( 
         psiXvalue(eta.x, eta.y ),
         psiYvalue(eta.x, eta.y ) ) ;
   if (DEBUG) std::cout << "[SIS::getXi] " << eta << " -> " << r << "\n" ;
   return r ;
}

double SIS::psiValue( double x, double y ) const {
   return einsteinR*sqrt( x*x + y*y ) ;
}
double SIS::psiXvalue( double x, double y ) const {
   double s = sqrt( x*x + y*y ) ;
   return einsteinR*x/s ;
}
double SIS::psiYvalue( double x, double y ) const {
   double s = sqrt( x*x + y*y ) ;
   return einsteinR*y/s ;
}

/* Second derivatives: with r = sqrt(x^2+y^2),
 *   psi_xx = xi0 y^2 / r^3,  psi_xy = -xi0 x y / r^3,
 *   psi_yy = xi0 x^2 / r^3 .
 */
double SIS::psiXXvalue( double x, double y ) const {
   double x2 = x*x, y2 = y*y ;
   double r = x2+y2 ;
   return einsteinR*y2 / ( r*sqrt(r) );
}
double SIS::psiXYvalue( double x, double y ) const {
   double x2 = x*x, y2 = y*y ;
   double r = x2+y2 ;
   return -einsteinR*x*y / ( r*sqrt(r) );
}
double SIS::psiYYvalue( double x, double y ) const {
   double x2 = x*x, y2 = y*y ;
   double r = x2+y2 ;
   return einsteinR*x2 / ( r*sqrt(r) );
}

double SIS::criticalXi( double phi ) const {
   return einsteinR ;
}
cv::Point2d SIS::caustic( double phi ) const {
   return cv::Point2d( 0, 0 ) ;
}
