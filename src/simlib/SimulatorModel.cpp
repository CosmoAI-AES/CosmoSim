/* (C) 2023,2026: Hans Georg Schaathun <georg@schaathun.net> *
 * Building on code by Simon Ingebrigtsen, Sondre Westbø Remøy,
 * Einar Leite Austnes, and Simon Nedreberg Runde
 */

#include "cosmosim/Simulator.h"
#include "simaux.h"

#include <cmath>
#include <omp.h>
#include <pybind11/pybind11.h>
namespace py = pybind11;

int debug = 0 ;

SimulatorModel::SimulatorModel() :
        nterms(10),
        source(NULL)
{ 
   if (DEBUG>1) std::cout << "[SimulatorModel] instantiating\n" ;
}

SimulatorModel::~SimulatorModel() { 
   imgDistorted.release() ;
   if (DEBUG>1) std::cout << "[SimulatorModel] destructing\n" ;
}

/* Getters for the images */

/** Get the actual source image, as if there were no lens.
 * This intended for visualiastion, showing the source in its
 * proper position. 
 */
cv::Mat SimulatorModel::getActual() const {
   cv::Mat imgApparent = getApparent() ;
   cv::Mat imgActual 
        = cv::Mat::zeros(imgApparent.size(), imgApparent.type());
   cv::Mat tr = (cv::Mat_<double>(2,3) << 1, 0, getEta().x, 0, 1, -getEta().y);
   cv::warpAffine(imgApparent, imgActual, tr, imgApparent.size()) ;
   return imgActual ; 

}

/** Get the source image centred at the origin in the middle of the image.
 * This is the image used for calculation of the distorted image.
 */
cv::Mat SimulatorModel::getApparent() const {
   return source->getImage() ;
}
cv::Mat SimulatorModel::getDistorted() const {
   if (DEBUG) std::cout << "[SimulatorModel::getDistorted()]\n" ;
   return imgDistorted ;
}

void SimulatorModel::update( ) {
   if ( DEBUG && lens != NULL ) {
      std::cout << "[SimulatorModel::update] Lens: " << lens->idString() << "\n" ;
   } ;
   updateApparentAbs() ;
   if (DEBUG) std::cout << "[SimulatorModel::update] Done updateApparentAbs()\n" ;
   /* The GIL must be released around updateInner() so that the worker
    * threads can run.  py::gil_scoped_release reacquires the GIL in its
    * destructor, also when updateInner() throws; the Py_*_ALLOW_THREADS
    * macros are not exception safe and would leave the thread state
    * detached from the GIL, crashing pybind11's error translation
    * (issue #245). */
   {
      py::gil_scoped_release gil;
      if (DEBUG) std::cout << "[SimulatorModel::update] thread section\n" << std::flush ;
      updateInner() ;
   }
}

void SimulatorModel::update( cv::Point2d xi ) {
   setXi( xi ) ;
   if (DEBUG) std::cout << "[SimulatorModel::update] " << xi << " Done setXi()\n" ;
   return updateInner() ;
}

cv::Mat SimulatorModel::getCritical() {
   cv::Mat src = getApparent() ;
   cv::Mat img = cv::Mat::zeros(src.size(), CV_8UC1 );
   drawCritical( img ) ;
   return img ;
}
cv::Mat SimulatorModel::getCaustics() {
   cv::Mat src = getApparent() ;
   cv::Mat img = cv::Mat::zeros(src.size(), CV_8UC1 );
   drawCaustics( img ) ;
   return img ;
}

/* Map a physical point to an integer pixel (col,row) in the image;
 * return false if the point falls outside the image. */
static bool imagePixel( cv::Point2d xy, cv::Mat img, cv::Point &ij ) {
   cv::Point rc = roundPixel( imageCoordinate( xy, img ) ) ;
   /* imageCoordinate() returns (row,col) */
   int row = rc.x, col = rc.y ;
   if ( row < 0 || col < 0 || row >= img.rows || col >= img.cols )
      return false ;
   ij = cv::Point( col, row ) ;
   return true ;
}

/* Draw one closed curve, given in physical co-ordinates, on the
 * image.  Points outside the image are dropped, and the curve is
 * drawn as one or more open polylines. */
static void drawCurve( cv::Mat img, std::vector<cv::Point2d> const & curve,
                       cv::Scalar colour ) {
   std::vector<cv::Point> pts ;
   for ( auto &xy : curve ) {
      cv::Point ij ;
      if ( imagePixel( xy, img, ij ) ) {
         pts.push_back( ij ) ;
      } else {
         if ( pts.size() > 1 )
            cv::polylines( img, pts, false, colour, 1, cv::LINE_AA ) ;
         pts.clear() ;
      }
   }
   if ( pts.size() > 1 )
      cv::polylines( img, pts, false, colour, 1, cv::LINE_AA ) ;
}
void SimulatorModel::drawCritical( cv::Mat img ) {
   /* The critical curve is drawn from the complete curves extracted
    * as zero contours of det A (Lens::criticalCurves()), which also
    * handles rays that cross the critical curve more than once and
    * rays that do not cross it at all (sparse clusters). */
   try {
      double extent = std::min( img.rows, img.cols )/2.0 ;
      int resolution = std::max( 128, (int)extent ) ;
      auto curves = lens->criticalCurves( extent, resolution ) ;
      cv::Scalar red = ( 3 == img.channels() )
            ? cv::Scalar( 0, 0, 255 ) : cv::Scalar( 255 ) ;
      for ( auto &curve : curves ) {
         drawCurve( img, curve, red ) ;
      }
   } catch ( std::exception & e ) {
      std::cerr << e.what() << std::endl ;
      std::cerr << "Critical Curves not drawn" << std::endl ;
   }
}
void SimulatorModel::drawCaustics( cv::Mat img ) {
   /* The caustics are drawn as the image of the critical curves
    * under the lens equation (Lens::causticCurves()), which gives
    * closed, anti-aliased polylines for every lens model with
    * potential derivatives - no closed-form caustic() is needed,
    * and rays without a crossing no longer abort the drawing. */
   try {
      double extent = std::min( img.rows, img.cols )/2.0 ;
      int resolution = std::max( 128, (int)extent ) ;
      auto curves = lens->causticCurves( extent, resolution ) ;
      cv::Scalar red = ( 3 == img.channels() )
            ? cv::Scalar( 0, 0, 255 ) : cv::Scalar( 255 ) ;
      for ( auto &curve : curves ) {
         /* The axisymmetric lenses (SIS, point mass) have a point
          * caustic: the curve collapses to a single pixel, where a
          * polyline draws nothing - mark the pixel instead. */
         cv::Point first ; int seen = 0 ;
         for ( auto &xy : curve ) {
            cv::Point ij ;
            if ( !imagePixel( xy, img, ij ) ) continue ;
            if ( seen == 0 ) { first = ij ; seen = 1 ; }
            else if ( ij != first ) { seen = 2 ; break ; }
         }
         if ( seen == 1 ) {
            if ( 3 == img.channels() )
               img.at<cv::Vec3b>( first.y, first.x ) =
                     cv::Vec3b( 0, 0, 255 ) ;
            else
               img.at<uchar>( first.y, first.x ) = 255 ;
         } else {
            drawCurve( img, curve, red ) ;
         }
      }
   } catch ( std::exception & e ) {
      std::cerr << e.what() << std::endl ;
      std::cerr << "Caustics not drawn" << std::endl ;
   }
}
void SimulatorModel::updateInner( ) {
    cv::Mat imgApparent = getApparent() ;

    if (DEBUG) std::cout << "[SimulatorModel::updateInner()] eta=" << getEta() << "\n" ;
    if ( DEBUG>1 ) {
      std::cout << "[SimulatorModel::updateInner()] xi=" << getXi()   
              << "; eta=" << getEta() << "; etaOffset=" << etaOffset << "\n" ;
      std::cout << "[SimulatorModel::updateInner()] nu=" << getNu()   
                << "\n" << std::flush ;
    }

    auto startTime = std::chrono::system_clock::now();

    this->calculateAlphaBeta() ;

    imgDistorted = cv::Mat::zeros(imgApparent.size(), imgApparent.type()) ;
    distort(imgApparent, imgDistorted);

    // Calculate run time for this function and print diagnostic output
    auto endTime = std::chrono::system_clock::now();
    if (DEBUG) std::cout << "Time to update(): " 
              << std::chrono::duration_cast<std::chrono::milliseconds>(endTime - startTime).count() 
              << " milliseconds" << std::endl << std::flush ;

}


/** The default implementation of distort() is intended for the roulette
 * formalism.  Several subclasses use this, but for Raytrace it is overridden.
 * The implementation depends on getDistortedPos() which must be implemented
 * by subclasses not overriding distort().
 */
void SimulatorModel::distort(const cv::Mat& src, cv::Mat& dst) {
    if (DEBUG) {
       std::cout << "[SimulatorModel::distort] " << omp_get_max_threads() << " OpenMP threads (maskMode="
                 << maskMode << ")\n" 
                 << "[SimulatorModel::distort] etaOffset=" << etaOffset 
		 << "; nu=" << nu << "; eta" << eta 
		 << "; referenceXi=" << referenceXi << std::endl ;
    }

    /* The mask window: rows outside it are left at zero (the
     * caller zeroed dst).  The runtime owns the row partition of
     * the window; each pixel writes only its own position and
     * the mask is checked per pixel, so the output does not
     * depend on the distribution. */
    double maskRadius = getMaskRadius() ;
    int lower=0, rng=dst.rows ; 
    if ( maskMode ) {
        double mrng ;
        cv::Point2d origin = getXi() ;
        cv::Point2d ij = imageCoordinate( origin, dst ) ;
        if (DEBUG) std::cout << "mask " << ij << " - " << origin << "\n" ;
        lower = floor( ij.x - maskRadius ) ;
        if ( lower < 0 ) lower = 0 ;
        mrng = dst.rows - lower ;
        rng = ceil( 2.0*maskRadius ) + 1 ;
        if ( rng > mrng ) rng = mrng ;
        if (DEBUG) std::cout << maskRadius << " - " << lower << "/" << rng << "\n" ;
    } else if (DEBUG) {
        std::cout << "[SimulatorModel] No mask \n" ;
    } 
    cv::Point2d xi = getXi() ;
    if (DEBUG>1) {
       std::cout << "[SimulatorModel::distort] refXi=" 
                 << xi << "; rows " << lower << ".." << lower+rng << std::endl ;
    }
    #pragma omp parallel for schedule(static)
    for (int row = lower; row < lower + rng; row++) {
        for (int col = 0; col < dst.cols; col++) {

            cv::Point2d pos, refij=cv::Point2d(row,col) ;

            // Set coordinate system with origin at the centre of mass
            // in the distorted image in the lens plane.
            cv::Point2d refxy = pointCoordinate( refij, dst ) ;
            cv::Point2d relpt = refxy - xi ;

            // Calculate distance and angle of the point evaluated 
            // relative to CoM (origin)
            double r = sqrt(relpt.x * relpt.x + relpt.y * relpt.y);

            if ( maskMode && r > maskRadius ) {
               if (DEBUG>1) std::cout << "[distort] Masking.\n" ;
            } else {
              double theta = relpt.x == 0 ? signf(relpt.y)*PI/2 : atan2(relpt.y, relpt.x);
              pos = this->getDistortedPos(r, theta);
              pos += etaOffset ;

              // The source plane is sampled bilinearly at the
              // mapped position (sub-pixel addressing, like the
              // sampled maps' reads); the accepted sampling region
              // is unchanged - only the value read changes, from
              // the nearest pixel to the interpolation.
              cv::Point2d srcpt = imageCoordinate( pos, src ) ;

              // If the position is within range, copy value from src to dst
              if (srcpt.x < src.rows-1 && srcpt.y < src.cols-1 && srcpt.x >= 0 && srcpt.y >= 0) {
                 if ( 3 == src.channels() ) {
                    dst.at<cv::Vec3b>(row, col) = bilinearSampleColour( src, srcpt );
                 } else {
                    dst.at<uchar>(row, col) = bilinearSample( src, srcpt );
                 }
              }
            }
        }
    }
}

/* Initialiser.  The default implementation does nothing.
 * This is correct for any subclass that does not need the alpha/beta tables. */
void SimulatorModel::calculateAlphaBeta() { 

    if ( lens == NULL ) {
        if (DEBUG) std::cout << "[calculateAlphaBeta] No lens - does nothing.\n" ;
    } else {
        cv::Point2d xi = getXi() ;
        if (DEBUG) std::cout << "[calculateAlphaBeta] [" << xi << "] ... \n" ;
        lens->calculateAlphaBeta( xi, nterms ) ;
        alphasReady = true ;
        if (DEBUG>1) std::cout << "[calculateAlphaBeta] done\n" 
           << std::flush ;
    }
}

/* Make sure the Roulette amplitudes are cached for the current
 * reference point.  RaytraceModel does not compute them during
 * update() - ray tracing never reads them - so callers retrieving
 * amplitudes (e.g. the CSV metadata output) go through here.  For
 * models that compute the tables during update(), this is a no-op. */
void SimulatorModel::ensureAlphaBeta() {
    if ( lens == NULL || alphasReady ) return ;
    if ( !referenceDefined ) {
       std::cerr << "[SimulatorModel::ensureAlphaBeta] Warning: the "
                 "apparent position is undefined; the amplitudes are "
                 "anchored at the degenerate reference point eta.\n" ;
    }
    SimulatorModel::calculateAlphaBeta() ;
}


/** *** Setters *** */

/* A.  Mode setters */
void SimulatorModel::setMaskMode(bool b) {
   if (DEBUG) std::cout
      << "[SimulatorModel::setMaskMode] " << b << std::endl ;
   maskMode = b ; 
}
void SimulatorModel::setBGColour(int b) { bgcolour = b ; }

/* B. Source model setter */
void SimulatorModel::setSource(Source *src) {
    if ( DEBUG ) {
      if ( NULL == src ) {
         std::cout << "[SimulatorModel::setSource] NULL source\n" ;
      } else {
         std::cout << "[SimulatorModel::setSource] setting source\n" ;
      }
    }
    source = src ;
}

/* C. Lens Model setter */
void SimulatorModel::setNterms(int n) {
   if (DEBUG) std::cout << "[SimulatorModel::setNterms] " << nterms 
                        << " -> " << n << std::endl ;
   nterms = n ;
}

/* D. Position (eta) setters */

/* Set the actual positions in the source plane using Cartesian Coordinates */
void SimulatorModel::setXY( double X, double Y ) {
   if (DEBUG>2) std::cout << "[SimulatorModel::setXY] (" << X
                        << ", " << Y << ")" << std::endl ;

    eta = cv::Point2d( X, Y ) ;

}

double SimulatorModel::getPhi( ) const {
    return atan2(eta.y, eta.x); // Angle relative to x-axis
}

/* Set the actual positions in the source plane using Polar Coordinates */
void SimulatorModel::setPolar( double R, double theta ) {
    double phi = PI*theta/180 ;
    eta = cv::Point2d( R*cos(phi), R*sin(phi) ) ;
}


/* Masking */
void SimulatorModel::maskImage( ) {
    maskImage( imgDistorted, 1 ) ;
}
void SimulatorModel::maskImage( double scale ) {
    maskImage( imgDistorted, scale ) ;
}
void SimulatorModel::markMask( ) {
    markMask( imgDistorted ) ;
}
void SimulatorModel::maskImage( cv::InputOutputArray imgD, double scale ) {

      cv::Mat imgDistorted = getDistorted() ;
      cv::Point2d origo = imageCoordinate( getXi(), imgDistorted ) ;
      origo = cv::Point2d( origo.y, origo.x ) ;
      cv::Mat mask( imgD.size(), CV_8UC1, cv::Scalar(255) ) ;
      cv::Mat black( imgD.size(), imgD.type(), cv::Scalar(0) ) ;
      cv::circle( mask, origo, scale*getMaskRadius(), cv::Scalar(0), cv::FILLED ) ;
      black.copyTo( imgD, mask ) ;
}
void SimulatorModel::markMask( cv::InputOutputArray imgD ) {
      cv::Mat imgDistorted = getDistorted() ;
      cv::Point2d origo = imageCoordinate( getXi(), imgDistorted ) ;
      origo = cv::Point2d( origo.y, origo.x ) ;
      cv::circle( imgD, origo, getMaskRadius(), cv::Scalar(255), 1 ) ;
      cv::circle( imgD, origo, 3, cv::Scalar(0), 1 ) ;
      cv::circle( imgD, origo, 1, cv::Scalar(0), cv::FILLED ) ;
}

/* Getters */
cv::Point2d SimulatorModel::getXi() const { 
   return referenceXi ;
}
double SimulatorModel::getXiAbs() const { 
   cv::Point2d xi = getXi() ;
   return sqrt( xi.x*xi.x + xi.y*xi.y ) ;
}
cv::Point2d SimulatorModel::getNu() const { 
   return nu ;
}

/** Get the source position \f$\beta\f$
 */
cv::Point2d SimulatorModel::getEta() const {
   // std::cout << "[getEta] " << eta << std::endl ;
   return eta ;
}
double SimulatorModel::getEtaSquare() const {
   return eta.x*eta.x + eta.y*eta.y ;
}

double SimulatorModel::getMaskRadius() const { 
   // return 1024*1024 ; 
   if ( maskRadius > 0 ) {
      return maskRadius ;
   } else {
      return getXiAbs() ; 
   }
}
void SimulatorModel::setNu( cv::Point2d n ) {
   nu = n ;
   referenceXi = nu ;
   etaOffset = cv::Point2d( 0, 0 ) ;
   alphasReady = false ;   // the reference point moved
   if (DEBUG) std::cout << "[setNu] etaOffset set to zero.\n" ;
}
void SimulatorModel::setXi( cv::Point2d xi1 ) {
   // xi1 is an alternative reference point \xi'
   referenceXi = xi1 ;   // reset \xi
   alphasReady = false ;   // the reference point moved

   // etaOffset is the difference between source point corresponding to the
   // reference point in the lens plane and the actual source centre
   if (DEBUG>2) std::cout << "[setXi] " << xi1 << std::endl ;
   etaOffset = getOffset( ) ;
}
void SimulatorModel::setLens( Lens *l ) {
   lens = l ;
   if (DEBUG) std::cout << "[SimulatorModel::setLens] " << lens->idString() << std::endl ;
}

cv::Point2d SimulatorModel::getRelativeEtaPy( double x, double y ) {
   return this->SimulatorModel::getRelativeEta( cv::Point2d( x, y ) ) ;
}
cv::Point2d SimulatorModel::getRelativeEta( cv::Point2d xi1 ) {
   // returns $\vec\eta''$
   cv::Point2d releta ;
   releta = getEta() - xi1 ;
   if (DEBUG) {
     std::cout << "[getRelativeEta] eta=" << getEta() << "; xi1=" << xi1
             << "; releta=" << releta << std::endl ;
   }
   return releta ;
}

cv::Point2d SimulatorModel::getOffset( ) {
   cv::Point2d releta, eta, r ; 
   double dx = lens->psiXvalue( referenceXi.x, referenceXi.y ),
	  dy = lens->psiYvalue( referenceXi.x, referenceXi.y ) ;

   dx = isnan( dx ) ? 0 : dx ;
   dy = isnan( dy ) ? 0 : dy ;

   releta = referenceXi - cv::Point2d( dx, dy ) ;
   eta = getEta() ;
   r = releta - eta ;

   if (DEBUG) {
     std::cout << "[getOffset] eta=" << eta << "; referenceXi=" << referenceXi
             << "; releta=" << releta 
             << "; return " << r << std::endl ;
   }

   // return is the difference between source point corresponding to the
   // reference point in the lens plane and the actual source centre
   return r ;
}

void SimulatorModel::updateApparentAbs( ) {
    cv::Point2d xi1 = lens->getXi( getEta() ) ;
    setNu( xi1 ) ;
}

void SimulatorModel::setMaskRadius( double r ) {
   maskRadius = r ;
}

/* Get the source position corresponding to the given observed position
 * (r,theta) in polar co-ordinates.  This is a helper for `distort()`.
 */
cv::Point2d SimulatorModel::getDistortedPos(double r, double theta) const {
   throw NotImplemented() ; 
}
