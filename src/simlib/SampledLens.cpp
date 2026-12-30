/* (C) 2023: Hans Georg Schaathun <georg@schaathun.net> */

/* This is only used as a base class for SampledPsiFunctionLens.  */

#include "cosmosim/Lens.h"
#include "simaux.h"

#include <stdexcept>
#include <cmath>

std::string SampledLens::idString() {
   return "SampledLens (Generic)" ;
};

/* Pixel offsets used by SampledLens::getXi() to probe the
 * sampled gradient around a source position where the fixed-point
 * iteration got stuck.  Three pixels is far enough to step off the
 * singularity pixel of any sensible sampling, and negligible
 * compared to the image scales. */
static const cv::Point xiProbeOffsets[] = {
   { 0, 3 }, { 0, -3 }, { 3, 0 }, { -3, 0 },
   { 3, 3 }, { 3, -3 }, { -3, 3 }, { -3, -3 } } ;

/* The number of probe directions in xiProbeOffsets. */
static const int xiProbeCount = 8 ;

cv::Point2d SampledLens::getXi( cv::Point2d eta ) {
    /* Thresholds.  An iteration that moves the point less than
     * xiStuck is treated as stuck - the deflection at a genuine
     * image is of the order of the Einstein radius, never tiny.
     * A probe gradient above xiProbeMin reveals the steep flank of
     * a singularity; a flat field gives small probes as well as a
     * small central gradient. */
    static const double xiStuck = 1e-6 ;
    static const double xiProbeMin = 1e-3 ;
    static const double xiCentre = 1e-6 ;

    cv::Point2d xi = iterateXi( eta, eta ) ;
    if ( cv::norm( cv::Mat(xi-eta), cv::NORM_L2 ) > xiStuck ) return xi ;

    /* The iteration did not move.  Either the field is flat at eta -
     * a source far outside the lens, whose apparent position is eta
     * itself - or eta falls on the pixel holding the lens
     * singularity, where the symmetric Sobel stencil returns a zero
     * gradient and the fixed point at eta is spurious.  Probe the
     * gradient on a ring of neighbouring pixels to tell the two
     * apart: around the singularity the flank gradient is orders of
     * magnitude larger than the stencil value at the cusp. */
    /* The probe ring is centred on the pixel of eta - an integer
     * pixel like every read, not the fractional coordinates. */
    cv::Point cen = roundPixel( imageCoordinate( eta, psi ) ) ;
    auto probeXY = [&]( int i, cv::Point2d *xy ) -> bool {
        cv::Point pij = cen + xiProbeOffsets[i] ;
        if ( pij.x < 0 || pij.y < 0
                || pij.x >= psi.rows || pij.y >= psi.cols )
            return false ;
        *xy = pointCoordinate( cv::Point2d( pij.x, pij.y ), psi ) ;
        return true ;
    } ;
    double gmax = 0 ;
    for ( int i = 0 ; i < xiProbeCount ; ++i ) {
        cv::Point2d xy ;
        if ( !probeXY( i, &xy ) ) continue ;
        double gx = psiXvalue( xy.x, xy.y ),
               gy = psiYvalue( xy.x, xy.y ) ;
        double g = sqrt( gx*gx + gy*gy ) ;
        if ( g > gmax ) gmax = g ;
    }
    if ( gmax < xiProbeMin ) return xi ;   /* flat field: keep eta */

    /* eta sits on the singularity of the sampled potential.  For a
     * source exactly at the lens centre the apparent position is
     * undefined (the image is an Einstein ring); fail loudly rather
     * than anchor the roulette series on the singularity. */
    if ( eta.x*eta.x + eta.y*eta.y < xiCentre*xiCentre ) {
        throw std::runtime_error(
              "SampledLens::getXi: source at the lens centre; "
              "the apparent position is undefined" ) ;
    }

    /* Recover the apparent position by restarting the iteration
     * from the probe points off the singularity, keeping the fixed
     * point on the source side - the primary image. */
    for ( int i = 0 ; i < xiProbeCount ; ++i ) {
        cv::Point2d xy ;
        if ( !probeXY( i, &xy ) ) continue ;
        bool cok = false ;
        cv::Point2d cand = iterateXi( eta, xy, &cok ) ;
        if ( !cok ) continue ;
        if ( cv::norm( cv::Mat(cand-eta), cv::NORM_L2 ) <= xiStuck ) continue ;
        if ( cand.dot( eta ) <= 0 ) continue ;
        return cand ;
    }
    throw std::runtime_error(
          "SampledLens::getXi: the source is on the sampled "
          "singularity and the apparent position could not be "
          "recovered" ) ;
}

void SampledLens::calculateAlphaBeta( cv::Point2d xi, int nterms ) {

    // Calculate all amplitudes for given X, Y, einsteinR

    int mp, m, s ;
    double C ;

    cv::Mat psi, matA, matB, matAouter, matBouter, matAx, matAy, matBx, matBy ;
    cv::Point pij ;

    psi = -this->getPsi() ;
    /* The read pixel is the same for every order, and the read is
     * bounds-checked like every map read (issue #304): an
     * evaluation point outside the map throws instead of reading
     * out of bounds. */
    pij = mapPixel( xi.x, xi.y ) ;

    if (DEBUG) std::cout
              << "[SampledLens::calculateAlphaBeta] xi " << xi
              << " reads pixel "
              << pij << "; nterms=" << nterms << "\n" ;

    for ( mp = 0; mp <= nterms; mp++){
        s = mp+1 ; m = mp ;
        if ( mp == 0 ) {
          // This is the outer base case, for m=0, s=1
          gradient(psi, matAouter, matBouter) ;
        } else {
          gradient(matAouter, matAx, matAy) ;
          gradient(matBouter, matBx, matBy) ;

          C = (m+1.0)/(m+1.0+s) ;
          //  if ( s == 1 ) C *= 2 ; // This is impossible, but used in the formula.

          matAouter = C*(matAx - matBy) ;
          matBouter = C*(matBx + matAy) ;
        }

        /* A deep copy is load-bearing here: the inner loop assigns
         * MatExprs (matA = C*(matAx + matBy)), and Mat::operator=
         * (MatExpr) evaluates IN PLACE into the existing buffer
         * whenever it already has the right size and type - it does
         * not rebind to a fresh one.  Without the clone, matA would
         * alias matAouter and the first inner assignment would
         * overwrite the outer recursion's data. */
        matA = matAouter.clone() ;
        matB = matBouter.clone() ;

        alphas_val.at(m, s) = matA.at<double>( pij.x, pij.y ) ;
        betas_val.at(m, s) =  matB.at<double>( pij.x, pij.y ) ;
        if (DEBUG) std::cout 
              << "SampledLens (" << m << ", " << s << ") alpha=" 
              << alphas_val.get(m, s)  << "; beta="
              << betas_val.get(m, s) << "\n"  ;

        while( s > 0 && m < nterms ) {
            ++m ; --s ;
            C = (m+1.0)/(m+1.0-s) ;
            if ( s == 0 ) C /= 2.0 ;

            gradient(matA, matAx, matAy) ;
            gradient(matB, matBx, matBy) ;

            matA = C*(matAx + matBy) ;
            matB = C*(matBx - matAy) ;

            alphas_val.at(m, s) = matA.at<double>( pij.x, pij.y ) ;
            betas_val.at(m, s) =  matB.at<double>( pij.x, pij.y ) ;
            if (DEBUG) std::cout 
              << "SampledLens (" << m << ", " << s << ") " 
              << alphas_val.get(m, s)  << "/"
              << betas_val.get(m, s) << "\n"  ;
        }
    }
}
/* Convert the physical position (x, y) to the (row, col) pixel
 * where the maps are read - imageCoordinate() packs the (row, col)
 * pair into the point as (.x, .y), rounded half-to-even as at the
 * call sites below - and check that the pixel lies inside the
 * sampled map: Mat::at() is unchecked, so an evaluation outside
 * the map would be undefined behaviour (observed: segfault), not
 * an error (issue #304).  The sampled lenses' own machinery stays
 * inside: the criticalXi() walk is bounded by psiSampleExtent(),
 * whose margin of one pixel accounts exactly for this rounding. */
cv::Point SampledLens::mapPixel( double x, double y ) const {
   cv::Point ij = roundPixel( imageCoordinate( cv::Point2d( x, y ), psi ) ) ;
   if ( ij.x < 0 || ij.x >= psi.rows || ij.y < 0 || ij.y >= psi.cols ) {
      throw std::out_of_range( "[SampledLens] position ("
            + std::to_string( x ) + ", " + std::to_string( y )
            + ") is outside the sampled map (extent +/-"
            + std::to_string( psiSampleExtent() ) + ")" ) ;
   }
   return ij ;
}

/* Every evaluation accessor reads its map here: the bounds check
 * of the rounded read (mapPixel, issue #304 - the extent is the
 * last valid position, half a pixel beyond it raises, so the
 * valid domain is unchanged), then a bilinear read of the 2x2
 * neighbourhood of the fractional image co-ordinates.
 *
 * A read at an exact pixel position takes that pixel alone (the
 * weights are 0 and 1), so it is bit for bit the at() value of
 * the historical rounded pipeline (issue #262); only off-grid
 * reads change, from the staircase to a continuous value.  The
 * neighbour beyond the map edge replicates the edge pixel, so
 * the domain does not shrink by the interpolation's margin.
 */
double SampledLens::mapValue( cv::Mat const & m, double x, double y ) const {
   mapPixel( x, y ) ;   /* the bounds check; the pixel itself is
                         * not used by the interpolated read */
   cv::Point2d rc = imageCoordinate( cv::Point2d( x, y ), psi ) ;
   int x0 = cvFloor( rc.x ), y0 = cvFloor( rc.y ) ;
   int x1 = x0 + 1, y1 = y0 + 1 ;
   /* Where the neighbourhood crosses the map edge, both rows
    * (columns) clamp to the edge pixel and the blend of equal
    * values is that pixel, whatever the weight - the edge is
    * replicated and the domain does not shrink. */
   if ( x0 < 0 ) x0 = 0 ;
   if ( y0 < 0 ) y0 = 0 ;
   if ( x1 >= m.rows ) x1 = m.rows - 1 ;
   if ( y1 >= m.cols ) y1 = m.cols - 1 ;
   double fx = rc.x - cvFloor( rc.x ),
          fy = rc.y - cvFloor( rc.y ) ;
   double top    = m.at<double>( x0, y0 )*(1-fy) + m.at<double>( x0, y1 )*fy ;
   double bottom = m.at<double>( x1, y0 )*(1-fy) + m.at<double>( x1, y1 )*fy ;
   return top*(1-fx) + bottom*fx ;
}

double SampledLens::psiValue( double x, double y ) const {
   return mapValue( psi, x, y ) ;
}
double SampledLens::psiXvalue( double x, double y ) const {
   return mapValue( psiX, x, y ) ;
}
double SampledLens::psiYvalue( double x, double y ) const {
   return mapValue( psiY, x, y ) ;
}

/* Derivatives sampled from the Sobel-filtered maps.
 *
 * The maps are stored in the natural image orientation (cf.
 * updatePsi() and simaux.h), every member holds the derivative
 * its name says, and the accessors read bilinearly around the
 * (row, col) from imageCoordinate() - continuous within a pixel,
 * and at exact pixel positions bit for bit the rounded read of
 * the historical pipeline (issue #262).  The public API is
 * Cartesian throughout.
 */
double SampledLens::psiXXvalue( double x, double y ) const {
   return mapValue( psiXX, x, y ) ;
}
double SampledLens::psiXYvalue( double x, double y ) const {
   return mapValue( psiXY, x, y ) ;
}
double SampledLens::psiYYvalue( double x, double y ) const {
   return mapValue( psiYY, x, y ) ;
}

double SampledLens::psiSampleStep() const {
   /* The map has one pixel per unit in the lens plane,
    * cf. updatePsi() and pointCoordinate(). */
   return 1.0 ;
}
double SampledLens::psiSampleExtent() const {
   if ( psi.empty() ) return 0 ;
   double ext = ( psi.cols < psi.rows ) ? psi.cols : psi.rows ;
   return ext/2.0 - 1.0 ;
}

void SampledLens::updateDerivatives( ) {
   /* First derivatives: gradient() gives dpsi/dx in its first
    * output and dpsi/dy in its second (natural storage), so every
    * member holds the derivative its name says.
    * psiXY is taken as d(psiY)/dx - the first output of the
    * third call - rather than d(psiX)/dy: the two compositions
    * agree in exact arithmetic but differ in rounding, and the
    * high-order roulette amplitudes are sensitive to it (issue
    * #262); this is the composition the historical pipeline
    * used, kept bit for bit. */
   gradient( psi, psiX, psiY ) ;
   cv::Mat scratch ;
   gradient( psiX, psiXX, scratch ) ;
   gradient( psiY, psiXY, psiYY ) ;
}

cv::Mat SampledLens::getPsi() const {
   return psi ;
}
void SampledLens::updatePsi( ) { 
   return updatePsi( cv::Size(400,400) ) ;
}
void SampledLens::updatePsi( cv::Size size ) { 
   return ; 
}

double SampledLens::getAlpha( cv::Point2d xi, int m, int s ) {
   throw NotImplemented() ;
}
double SampledLens::getBeta( cv::Point2d xi, int m, int s ) {
   throw NotImplemented() ;
}

double SampledLens::getAlphaXi( int m, int s ) {
   return alphas_val.get(m, s) ;
}
double SampledLens::getBetaXi( int m, int s ) {
   return betas_val.get(m, s) ;
}

