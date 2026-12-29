/* (C) 2023: Hans Georg Schaathun <georg@schaathun.net> */

/* This is only used as a base class for SampledPsiFunctionLens.  */

#include "cosmosim/Lens.h"
#include "simaux.h"

#include <stdexcept>
#include <cmath>

std::string SampledLens::idString() {
   return "SampledLens (Generic)" ;
};

/* Pixel offsets (row, col) used by SampledLens::getXi() to probe the
 * sampled gradient around a source position where the fixed-point
 * iteration got stuck.  Three pixels is far enough to step off the
 * singularity pixel of any sensible sampling, and negligible
 * compared to the image scales. */
static const int xiProbeOffsets[][2] = {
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
    cv::Point2d ij = imageCoordinate( eta, psi ) ;
    auto probeXY = [&]( int i, cv::Point2d *xy ) -> bool {
        cv::Point pij( (int)ij.x + xiProbeOffsets[i][0],
                       (int)ij.y + xiProbeOffsets[i][1] ) ;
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
    cv::Point2d ij ;

    psi = -this->getPsi() ;
    ij = imageCoordinate( xi, psi ) ;

    if (DEBUG) std::cout
              << "[SampledLens::calculateAlpaBeta] xi " << xi
              << " in pixel coordinates is "
              << ij << "; nterms=" << nterms << "\n" ;

    for ( mp = 0; mp <= nterms; mp++){
        s = mp+1 ; m = mp ;
        if ( mp == 0 ) {
          // This is the outer base case, for m=0, s=1
          gradient(psi, matBouter, matAouter) ;
        } else {
          gradient(matAouter, matAy, matAx) ;
          gradient(matBouter, matBy, matBx) ;

          C = (m+1.0)/(m+1.0+s) ;
          //  if ( s == 1 ) C *= 2 ; // This is impossible, but used in the formula.

          matAouter = C*(matAx - matBy) ;
          matBouter = C*(matBx + matAy) ;
        }

        matA = matAouter.clone() ;
        matB = matBouter.clone() ;

        alphas_val[m][s] = matA.at<double>( ij ) ;
        betas_val[m][s] =  matB.at<double>( ij ) ;
        if (DEBUG) std::cout 
              << "SampledLens (" << m << ", " << s << ") alpha=" 
              << alphas_val[m][s]  << "; beta="
              << betas_val[m][s] << "\n"  ;

        while( s > 0 && m < nterms ) {
            ++m ; --s ;
            C = (m+1.0)/(m+1.0-s) ;
            if ( s == 0 ) C /= 2.0 ;

            gradient(matA, matAy, matAx) ;
            gradient(matB, matBy, matBx) ;

            matA = C*(matAx + matBy) ;
            matB = C*(matBx - matAy) ;

            alphas_val[m][s] = matA.at<double>( ij ) ;
            betas_val[m][s] =  matB.at<double>( ij ) ;
            if (DEBUG) std::cout 
              << "SampledLens (" << m << ", " << s << ") " 
              << alphas_val[m][s]  << "/"
              << betas_val[m][s] << "\n"  ;
        }
    }
}
double SampledLens::psiValue( double x, double y ) const { 
   cv::Point2d ij = imageCoordinate( cv::Point2d( x, y ), psi ) ;
   return psi.at<double>( ij ) ;
}
/* The first-derivative accessors read the opposite member to
 * compensate the transposed member names (psiX holds dpsi/dy and
 * psiY holds dpsi/dx, cf. updateDerivatives()); the public API
 * is Cartesian throughout. */
double SampledLens::psiXvalue( double x, double y ) const {
   cv::Point2d ij = imageCoordinate( cv::Point2d( x, y ), psi ) ;
   return psiY.at<double>( ij ) ;
}
double SampledLens::psiYvalue( double x, double y ) const { 
   cv::Point2d ij = imageCoordinate( cv::Point2d( x, y ), psi ) ;
   return psiX.at<double>( ij ) ;
}

/* Derivatives sampled from the maps.
 *
 * The maps are stored transposed (cf. simaux.h), so gradient()
 * returns the derivative along the physical y direction in its
 * first output and along x in its second output.  The
 * first-derivative members are named the opposite way round
 * (psiX holds dpsi/dy and psiY holds dpsi/dx); the accessors
 * compensate by reading the opposite member, so the public API
 * is Cartesian throughout.  The second-derivative members hold
 * the derivatives their names say.
 */
double SampledLens::psiXXvalue( double x, double y ) const {
   cv::Point2d ij = imageCoordinate( cv::Point2d( x, y ), psi ) ;
   return psiXX.at<double>( ij ) ;
}
double SampledLens::psiXYvalue( double x, double y ) const {
   cv::Point2d ij = imageCoordinate( cv::Point2d( x, y ), psi ) ;
   return psiXY.at<double>( ij ) ;
}
double SampledLens::psiYYvalue( double x, double y ) const {
   cv::Point2d ij = imageCoordinate( cv::Point2d( x, y ), psi ) ;
   return psiYY.at<double>( ij ) ;
}

void SampledLens::updateDerivatives( ) {
   /* First derivatives.  gradient() gives dpsi/dy in its first
    * output, so the member named psiX ends up holding dpsi/dy
    * and psiY holding dpsi/dx; the accessors compensate (see
    * the comment above the second-derivative accessors). */
   gradient( psi, psiX, psiY ) ;
   /* Second derivatives:
    * d(psiY)/dx = psi_xx,  d(psiX)/dy = psi_yy,
    * d(psiX)/dx = psi_xy . */
   cv::Mat scratch ;
   gradient( psiY, scratch, psiXX ) ;
   gradient( psiX, psiYY, psiXY ) ;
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
   return alphas_val[m][s] ;
}
double SampledLens::getBetaXi( int m, int s ) {
   return betas_val[m][s] ;
}

