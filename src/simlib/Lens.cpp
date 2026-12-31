/* (C) 2024: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Lens.h"
#include "simaux.h"

#include <cmath>
#include <stdexcept>
#include <string>

#include <omp.h>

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
double Lens::psiSampleStep() const { return 0 ; }
double Lens::psiSampleExtent() const { return 0 ; }
cv::Point2d Lens::caustic( double phi ) const {
   /* Generic implementation: the caustic point is the image of the
    * critical point in the direction phi under the lens equation,
    * eta = xi - grad psi.  The critical radius comes from
    * criticalXi(), so every lens with potential derivatives has a
    * caustic; closed forms (SIS, SIE) override this. */
   double r = criticalXi( phi ) ;
   cv::Point2d xi( r * std::cos( phi ), r * std::sin( phi ) ) ;
   return cv::Point2d( xi.x - psiXvalue( xi.x, xi.y ),
                       xi.y - psiYvalue( xi.x, xi.y ) ) ;
}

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
   double dmax = psiSampleExtent() ;
   double rmax = ( dmax > 0 ) ? dmax : 1e9 ;

   /* det A is not meaningful at radii smaller than a few sampling
    * steps (sampled lenses), so the search starts beyond them. */
   double rmin = 5*psiSampleStep() ;
   if ( rmin < 1e-6 ) rmin = 1e-6 ;
   if ( rmin > rmax ) rmin = rmax/2 ;

   /* Geometric search outward for a sign change of det A along the
    * ray.  For singular lens models det A < 0 near the centre and
    * det A -> 1 at infinity, so a sign change exists whenever the
    * ray crosses the critical curve.  The search is bounded by the
    * sampled map (rmax): evaluating det A beyond it would read the
    * derivative maps out of bounds. */
   double rprev = rmin, r = rmin ;
   double dprev = detA( rprev*c, rprev*s ) ;
   double d = dprev ;
   int n = 0 ;
   while ( ( (dprev > 0) == (d > 0) ) && r < rmax && n < 200 ) {
      rprev = r ; dprev = d ;
      r *= 1.25 ;
      if ( r > rmax ) r = rmax ;  /* stay inside the sampled map */
      d = detA( r*c, r*s ) ;
      ++n ;
   }
   if ( (dprev > 0) == (d > 0) ) {
      std::string msg =
            "criticalXi: no critical point on the ray phi = "
            + std::to_string( phi ) ;
      if ( psiSampleStep() > 0 ) {
         msg += " (searched " + std::to_string( rmin ) + " to "
              + std::to_string( rmax )
              + ", the extent of the sampled map)" ;
      }
      throw std::runtime_error( msg ) ;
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

/* Refine the grid point \a p on the critical curve to the zero of
 * det A, searching along the radial direction within a few grid
 * cells (\a cell is the grid step).  This gives sub-cell accuracy;
 * \a p is returned unchanged when no sign change is found locally.
 * Inside the noisy centre of a sampled potential (the cut-out that
 * criticalCurves() paints), the refinement is skipped; the
 * analytic lenses are smooth all the way in. */
static cv::Point2d refineCriticalPoint( Lens const * lens,
                                        cv::Point2d p, double cell ) {
   double r = sqrt( p.x*p.x + p.y*p.y ) ;
   if ( r == 0 || r < 5*lens->psiSampleStep() ) return p ;
   double s = cell/r ;
   double d0 = lens->detA( p.x, p.y ) ;
   for ( int dir = 1 ; dir >= -1 ; dir -= 2 ) {
      /* Walk away from the point, first outward, then inward, until
       * det A changes sign; the point sits on the boundary of the
       * negative region, so one of the two directions brackets the
       * crossing. */
      double t1 = 1.0, t2 = 1.0 ;
      double d1 = d0, d2 = d0 ;
      int steps = 0 ;
      while ( ( (d2 < 0) == (d0 < 0) ) && steps < 4 ) {
         t1 = t2 ; t2 += dir*s ; ++steps ;
         d2 = lens->detA( t2*p.x, t2*p.y ) ;
      }
      if ( steps > 0 && ( (d2 < 0) != (d0 < 0) ) ) {
         /* Bisection between the bracketing points. */
         for ( int i=0 ; i<25 ; ++i ) {
            double tm = 0.5*(t1+t2) ;
            double dm = lens->detA( tm*p.x, tm*p.y ) ;
            if ( (dm < 0) == (d1 < 0) ) { t1 = tm ; }
            else { t2 = tm ; }
         }
         double tm = 0.5*(t1+t2) ;
         return tm*p ;
      }
   }
   return p ;
}

std::vector<std::vector<cv::Point2d>> Lens::criticalCurves(
        double extent, int resolution ) const {
   std::vector<std::vector<cv::Point2d>> curves ;
   if ( resolution < 4 || extent <= 0 ) return curves ;

   /* Sampled potentials must not be evaluated outside the map. */
   double dmax = psiSampleExtent() ;
   if ( dmax > 0 && extent > dmax ) extent = dmax ;

   /* Paint the region where the amplification is negative
    * (det A < 0); the critical curve is its boundary.  Points
    * within a few sampling steps of the centre are not meaningful
    * for sampled lenses and are painted with the region: for the
    * singular models the centre is inside the region anyway, and
    * painting avoids tracing contours in the noise of the
    * tabulated potential. */
   double rmin = 5*psiSampleStep() ;
   cv::Mat mask = cv::Mat::zeros( resolution, resolution, CV_8UC1 ) ;
   double scale = 2*extent/(resolution-1) ;
   /* Each mask cell is written by exactly one thread - rows are
    * distributed statically over the threads and every (row,col)
    * is visited once - and detA() is a const, pure evaluation of
    * the lens (closed forms for the analytic models, reads from
    * the prebuilt maps for the sampled models), so there are no
    * races and the mask does not depend on the thread count.  No
    * Python API is called inside the region. */
   #pragma omp parallel for schedule(static)
   for ( int row=0 ; row<resolution ; ++row ) {
      double y = extent - row*scale ;
      for ( int col=0 ; col<resolution ; ++col ) {
         double x = -extent + col*scale ;
         if ( x*x + y*y < rmin*rmin || detA(x,y) < 0 )
            mask.at<uchar>(row,col) = 255 ;
      }
   }

   std::vector<std::vector<cv::Point>> contours ;
   cv::findContours( mask, contours, cv::RETR_LIST,
                     cv::CHAIN_APPROX_NONE ) ;

   /* Drop the contours that are not critical curves, in one pass:
    * the traced edge of the painted cut-out (when the negative
    * region lies entirely inside it, the traced boundary is the
    * edge of the painted disc - every vertex is strictly closer to
    * the centre than rmin, while any genuine contour reaches
    * beyond the cut-out), the traced window border (when the
    * negative region covers the entire search window,
    * findContours traces the window edge - every vertex lies on
    * the border, while a genuine curve clipped by the window has
    * vertices off it, so the curve is outside the searched
    * domain (#316), and the degenerate
    * one- and two-pixel contours (noise, not curves). */
   std::vector<std::vector<cv::Point>> traced ;
   traced.reserve( contours.size() ) ;
   for ( auto &contour : contours ) {
      if ( contour.size() <= 2 ) continue ;
      bool spurious = false ;
      if ( rmin > 0 ) {
         spurious = true ;
         for ( auto &ij : contour ) {
            double x = -extent + ij.x*scale ;
            double y = extent - ij.y*scale ;
            if ( x*x + y*y >= rmin*rmin ) { spurious = false ; break ; }
         }
      }
      if ( !spurious ) {
         /* A contour whose every vertex lies on the window border
          * is the traced window edge itself, not a critical curve:
          * the negative region covers the whole search window, so
          * the true curve lies outside it (#316).  A genuine curve
          * clipped by the window has vertices off the border. */
         spurious = true ;
         for ( auto &ij : contour ) {
            if ( ij.x > 0 && ij.x < resolution-1
                  && ij.y > 0 && ij.y < resolution-1 ) {
               spurious = false ; break ;
            }
         }
      }
      if ( spurious ) continue ;
      traced.push_back( std::move( contour ) ) ;
   }
   contours.swap( traced ) ;

   /* Flatten the contour vertices and refine each independently:
    * refineCriticalPoint() is a local radial bisection calling
    * only detA(), every vertex is written by exactly one thread,
    * and the serial assembly below preserves the vertex order, so
    * the polygons are identical for every thread count. */
   size_t ngrid = 0 ;
   for ( auto &contour : contours ) ngrid += contour.size() ;
   std::vector<cv::Point2d> grid( ngrid ), refined( ngrid ) ;
   size_t k = 0 ;
   for ( auto &contour : contours ) {
      /* findContours returns (col,row); invert the grid mapping.
       * The refinement to the zero of det A follows below. */
      for ( auto &ij : contour )
         grid[k++] = cv::Point2d( -extent + ij.x*scale,
                                   extent - ij.y*scale ) ;
   }
   #pragma omp parallel for schedule(static)
   for ( int i=0 ; i<(int)ngrid ; ++i ) {
      refined[i] = refineCriticalPoint( this, grid[i], scale ) ;
   }

   /* Serial assembly, preserving the vertex order. */
   k = 0 ;
   for ( auto &contour : contours ) {
      std::vector<cv::Point2d> curve ;
      curve.reserve( contour.size() ) ;
      for ( size_t j=0 ; j<contour.size() ; ++j )
         curve.push_back( refined[k++] ) ;
      curves.push_back( std::move( curve ) ) ;
   }
   if (DEBUG) std::cout << "[Lens::criticalCurves] " << curves.size()
             << " curve(s) found\n" ;

   /* No curve survived the cut-out filter: report in the
    * manner of criticalXi() (#316).  For a sampled lens, a
    * negative-determinant region entirely inside the central
    * cut-out cannot be told apart from the tabulated noise there
    * (cf. Validation/criticalcurves-cutout), so the curve is
    * unresolvable at the data's sampling rate - an information
    * limit, not a defect (#303); the cut-out is stated in both
    * sampling steps and lens-plane units.  For an analytic lens,
    * there is simply no critical curve within the searched
    * domain (#316). */
   if ( curves.empty() ) {
      std::string msg = "criticalCurves: no critical curve" ;
      if ( psiSampleStep() > 0 ) {
         msg += " resolvable at the data's sampling rate: no "
                "negative-amplification region outside the central "
                "cut-out (searched +/-"
              + std::to_string( extent )
              + ", the extent of the sampled map; the cut-out is 5 "
                "sampling steps = "
              + std::to_string( 5*psiSampleStep() )
              + " lens-plane units; issues #303, #316)" ;
      } else {
         msg += " within the searched domain (+/-"
              + std::to_string( extent ) + "; issue #316)" ;
      }
      throw std::runtime_error( msg ) ;
   }
   return curves ;
}

std::vector<std::vector<cv::Point2d>> Lens::causticCurves(
        double extent, int resolution ) const {
   /* The caustic is the image of the critical curve under the lens
    * equation, eta = xi - grad psi (xi), applied to every vertex of
    * the refined critical polygons; this is generic over every lens
    * model with potential derivatives. */
   auto critical = criticalCurves( extent, resolution ) ;
   std::vector<std::vector<cv::Point2d>> curves ;

   /* Flatten the vertices and map each independently: the gradient
    * values are const, pure evaluations of the lens (as detA() in
    * criticalCurves()), every vertex is written by exactly one
    * thread, and the serial assembly preserves the curve
    * structure, so the output is identical for every thread
    * count.  No Python API is called inside the region. */
   size_t nflat = 0 ;
   for ( auto &ccurve : critical ) nflat += ccurve.size() ;
   std::vector<cv::Point2d> flat( nflat ), image( nflat ) ;
   size_t k = 0 ;
   for ( auto &ccurve : critical )
      for ( auto &xi : ccurve )
         flat[k++] = xi ;
   #pragma omp parallel for schedule(static)
   for ( int i=0 ; i<(int)nflat ; ++i ) {
      image[i] = cv::Point2d(
            flat[i].x - psiXvalue( flat[i].x, flat[i].y ),
            flat[i].y - psiYvalue( flat[i].x, flat[i].y ) ) ;
   }

   /* Serial assembly, preserving the curve structure. */
   k = 0 ;
   for ( auto &ccurve : critical ) {
      std::vector<cv::Point2d> caustic ;
      caustic.reserve( ccurve.size() ) ;
      for ( size_t j=0 ; j<ccurve.size() ; ++j )
         caustic.push_back( image[k++] ) ;
      curves.push_back( std::move( caustic ) ) ;
   }
   if (DEBUG) std::cout << "[Lens::causticCurves] " << curves.size()
             << " caustic(s) found\n" ;
   return curves ;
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

