/* (C) 2024: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Lens.h"
#include "simaux.h"

#include <stdexcept>
#include <string>

Lens::Lens() { 
   if (DEBUG>1) std::cout << "[Lens] init " << this->idString() << "\n" ;
}

Lens::~Lens() { 
   if (DEBUG>1) std::cout << "[Lens] destructing " << idString() << "\n" ;
}

cv::Point2d Lens::iterateXi( cv::Point2d eta, cv::Point2d x0, bool *ok ) {

   cv::Point2d xi0, xi1 = x0 ;
   int cont = 1, count = 0, maxcount = 200 ;
   double dist = 1, threshold = 1e-9 ;
   if ( ok != nullptr ) *ok = false ;

   /** This block makes a fix-point iteration to find \f$\xi\f$. */
   while ( cont ) {
      xi0 = xi1 ;
      double x = psiXvalue( xi0.x, xi0.y ),
             y = psiYvalue( xi0.x, xi0.y ) ;
      if (DEBUG) std::cout
	   << "[Lens] Fix pt it'n " << count
           << "; xi0=" << xi0 << "; Delta eta = " << x << ", " << y << "\n" ;
      if ( std::isnan( x ) ) x = 0 ;
      if ( std::isnan( y ) ) y = 0 ;
      if ( std::isinf( x ) || std::isinf( y ) ) {
         cont = 0 ; break ;
      }
      xi1 = eta + cv::Point2d( x, y ) ;
      dist = cv::norm( cv::Mat(xi1-xi0), cv::NORM_L2 ) ;
      if ( dist < threshold ) { cont = 0 ; if ( ok != nullptr ) *ok = true ; }
      if ( ++count > maxcount ) cont = 0 ;
   }
   if (DEBUG) {
      if ( dist > threshold ) {
         std::cout << "Bad approximation of xi: xi0=" << xi0 
            << "; xi1=" << xi1 << "; dist=" << dist << "\n" ;
      } else {
         std::cout << "[Lens] Good approximation: xi0=" << xi0 
            << "; xi1=" << xi1 << "\n" ;
      }
   }
   return xi1 ;
}

cv::Point2d Lens::getXi( cv::Point2d eta ) {
   cv::Point2d xi = iterateXi( eta, eta ) ;
   if (DEBUG) std::cout << "[Lens::getXi] " << eta << " -> " << xi << "\n" ;
   return xi ;
}

void Lens::calculateAlphaBeta( cv::Point2d, int ) { throw NotImplemented() ; }
double Lens::getAlphaXi( int m, int s ) { throw NotImplemented() ; }
double Lens::getBetaXi( int m, int s ) { throw NotImplemented() ; }
double Lens::getAlpha( cv::Point2d xi, int m, int s ) { throw NotImplemented() ; }
double Lens::getBeta( cv::Point2d xi, int m, int s ) { throw NotImplemented() ; }

double Lens::psiValue( double x, double y ) const { throw NotImplemented() ; }
double Lens::psiXvalue( double x, double y ) const { throw NotImplemented() ; }
double Lens::psiYvalue( double x, double y ) const { throw NotImplemented() ; }
double Lens::psiXXvalue( double x, double y ) const { throw NotImplemented() ; }
double Lens::psiXYvalue( double x, double y ) const { throw NotImplemented() ; }
double Lens::psiYYvalue( double x, double y ) const { throw NotImplemented() ; }
cv::Point2d Lens::caustic( double phi ) const { throw NotImplemented() ; }

/* Critical curves.
 *
 * The critical curve is the set of points where det A = 0, where A
 * is the amplification matrix.  This is the definition used by the
 * generic criticalXi(); see the cosmowiki (chapter-critical and
 * critical-implementation) for the mathematics.
 */

double Lens::detA( double x, double y ) const {
   /* A = I - H(psi), so
    *   det A = (1-psi_xx)(1-psi_yy) - psi_xy^2 . */
   double xx = psiXXvalue( x, y ) ;
   double xy = psiXYvalue( x, y ) ;
   double yy = psiYYvalue( x, y ) ;
   return (1-xx)*(1-yy) - xy*xy ;
}

double Lens::criticalXi( double phi ) const {
   double c = cos(phi), s = sin(phi) ;

   /* Geometric search outward for a sign change of det A along the
    * ray.  For singular lens models det A < 0 near the centre and
    * det A -> 1 at infinity, so a sign change exists whenever the
    * ray crosses the critical curve. */
   double rprev = 1e-6, r = 1e-6 ;
   double dprev = detA( rprev*c, rprev*s ) ;
   double d = dprev ;
   int n = 0 ;
   while ( ( (dprev > 0) == (d > 0) ) && r < 1e9 && n < 200 ) {
      rprev = r ; dprev = d ;
      r *= 1.25 ;
      d = detA( r*c, r*s ) ;
      ++n ;
   }
   if ( (dprev > 0) == (d > 0) ) {
      throw std::runtime_error(
            "criticalXi: no critical point on the ray phi = "
            + std::to_string( phi ) ) ;
   }

   /* Bisection between the last pair of points with opposite
    * signs; this converges to the innermost crossing on the ray. */
   for ( int i=0 ; i<100 ; ++i ) {
      double mid = 0.5*(rprev+r) ;
      double dm = detA( mid*c, mid*s ) ;
      if ( (dm > 0) == (dprev > 0) ) {
         rprev = mid ; dprev = dm ;
      } else {
         r = mid ; d = dm ;
      }
      if ( r-rprev < 1e-13*(r+rprev) ) break ;
   }
   if (DEBUG) std::cout << "[Lens::criticalXi] phi=" << phi
             << "; xi=" << 0.5*(rprev+r) << "\n" ;
   return 0.5*(rprev+r) ;
}

std::string Lens::idString() {
   return "Lens (Superclass)" ;
};

double Lens::getAlphaPy( double x, double y, int m, int s ) {
  return  getAlpha( cv::Point2d(x,y), m, s ) ;
}
double Lens::getBetaPy( double x, double y, int m, int s ) {
  return  getBeta( cv::Point2d(x,y), m, s ) ;
}

