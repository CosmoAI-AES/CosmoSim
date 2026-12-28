/* (C) 2023: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Simulator.h"

#include <cmath>
#include <iostream>
#include <omp.h>
#include "simaux.h"

cv::Point2d RaytraceModel::calculateEta( cv::Point2d xi ) {
   cv::Point2d xy = cv::Point2d(
         lens->psiXvalue( xi.x, xi.y ),
         lens->psiYvalue( xi.x, xi.y ) ) ;
   /* psiXvalue/psiYvalue are defined in
    *   PsiFunctionLens, based on evaluation of analytic derivatives
    *   Lens, based on a sampled array of derivative evaluations
    * SampledPsiFunctionLens relies on the definition in Lens and calculates
    * the sampled array using a differentiation filter on a sampling of psi.
    * In roulette mode the differentiated arrays are used for the xi solve
    * (updateApparentAbs) and the amplitudes; in raytrace mode they serve
    * the deflection calculation only - the raytraced image does not
    * depend on the reference point xi.
    */
   return (xi - xy) ;
}
void RaytraceModel::distort(int begin, int end, const cv::Mat& src, cv::Mat& dst) {

    for (int row = begin; row < end; row++) {
        for (int col = 0; col < dst.cols; col++) {

            cv::Point2d eta, xi, ij ;

            xi = pointCoordinate( cv::Point2d( row, col ), dst ) ;
            eta = calculateEta( xi ) - getEta() ;
            ij = imageCoordinate( eta, src ) ;
  
            if (ij.x <= src.rows-1 && ij.y <= src.cols-1 && ij.x >= 0 && ij.y >= 0) {
                 if ( 3 == src.channels() ) {
                    dst.at<cv::Vec3b>(row, col) = src.at<cv::Vec3b>( ij.x, ij.y );
                 } else {
                    dst.at<uchar>(row, col) = src.at<uchar>( ij.x, ij.y );
                 }
            }
        }
    }
}

/* getDistortedPos() is not used for raytracing, but
 * it has to be defined, since it is declared in the superclass.  */
cv::Point2d RaytraceModel::getDistortedPos(double r, double theta) const {
   throw NotImplemented() ;
};

void RaytraceModel::undistort(const cv::Mat& src, cv::Mat& dst) {

    for (int row = 0; row < dst.rows; row++) {
        for (int col = 0; col < dst.cols; col++) {

            cv::Point2d eta, ij, srcPos ;

            srcPos = pointCoordinate( cv::Point2d( row, col ), src ) ;
            eta = calculateEta( srcPos ) ;
            ij = imageCoordinate( eta, dst ) ;
  
            if (ij.x <= dst.rows-1 && ij.y <= dst.cols-1 && ij.x >= 0 && ij.y >= 0) {
                 if ( 3 == src.channels() ) {
                    dst.at<cv::Vec3b>(ij.x, ij.y ) = src.at<cv::Vec3b>( row, col ) ;
                 } else {
                    int px = dst.at<uchar>(ij.x, ij.y ) = src.at<uchar>(row, col) ;
                 }
            }
        }
    }
}

/* This just splits the image space in chunks and runs distort() in parallel */
void RaytraceModel::parallelDistort(const cv::Mat& src, cv::Mat& dst) {
    if (DEBUG) {
       std::cout << "[RaytraceModel::parallelDistort] " << lens->idString()
          << " (" << source->idString() << ")\n" ;
    }

    /* The image is split into n contiguous chunks of ceil(rows/n)
     * rows (the last clamped at the image bottom) and distributed
     * by the runtime.  distort() writes only its own rows, so the
     * output does not depend on the chunking; a team smaller than
     * n simply takes several chunks each, so every row is covered. */
    int n = omp_get_max_threads() ;
    int rng1 = ( dst.rows + n - 1 ) / n ;
    #pragma omp parallel for schedule(static)
    for ( int i = 0; i < n; i++ ) {
        int begin = rng1 * i ;
        int end = begin + rng1 ;
        if ( end > dst.rows ) end = dst.rows ;
        distort( begin, end, src, dst ) ;
    }
}

/* The raytraced image does not depend on the reference point xi -
 * distort() maps every pixel through the lens equation using eta
 * and the deflection field only - but the base-class update()
 * pipeline still solves the lens equation for the public API (getNu,
 * getOffset, the CLI metadata).  For a source exactly behind the
 * lens the apparent position is undefined (the image is an Einstein
 * ring) and SampledLens::getXi rightly throws, since a roulette
 * series cannot be anchored on the singularity; a plain SIS returns
 * NaN for the same physical situation.  Ray tracing needs neither
 * the reference point nor the amplitudes, so tolerate the undefined
 * position instead of aborting the simulation (issue #261): fall
 * back to nu = eta and say so loudly.  RouletteModel inherits the
 * base implementation and keeps failing, as it must. */
void RaytraceModel::updateApparentAbs() {
   bool ok = true ;
   try {
      SimulatorModel::updateApparentAbs() ;
      cv::Point2d xi = getXi() ;
      ok = std::isfinite( xi.x ) && std::isfinite( xi.y ) ;
   } catch ( std::exception & e ) {
      std::cerr << "[RaytraceModel] " << e.what() << std::endl ;
      ok = false ;
   }
   if ( ok ) {
      referenceDefined = true ;
   } else {
      std::cerr << "[RaytraceModel] Apparent position undefined; "
                "raytrace continues with nu = eta "
                "(the raytraced image does not depend on the "
                "reference point).\n" ;
      setNu( getEta() ) ;
      referenceDefined = false ;
   }
}

/* Ray tracing does not use the Roulette amplitudes, so they are not
 * computed during update(); ensureAlphaBeta() computes them on
 * demand, at the reference point, for callers who ask for them
 * (e.g. the CSV metadata output). */
void RaytraceModel::calculateAlphaBeta() {
}
