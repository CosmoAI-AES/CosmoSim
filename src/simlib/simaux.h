/* (C) 2023: Hans Georg Schaathun <georg@schaathun.net> */

/**
 * \file simlib/simaux.h
 * \brief Auxiliary routines for image coordinates and numerical
 * differentiation (internal to the simlib library).
 * \ingroup simlib_core
 */

#include "cosmosim/Simulator.h"

#define signf(y)  ( y < 0 ? -1 : +1 )

// Add some lines to the image for reference
// void refLines(cv::Mat& ) ;
/** \brief The factorial of \a n, as a double. */
double factorial_(unsigned int) ;
/** \brief Numerical x-derivative of the input image. */
void diffX(cv::InputArray, cv::OutputArray ) ;
/** \brief Numerical y-derivative of the input image. */
void diffY(cv::InputArray, cv::OutputArray ) ;

/* Co-ordinate conventions.
 *
 * + Positions in the lens plane are Cartesian \f$(x, y)\f$
 *   throughout the public API and the analytic lens models.
 * + Image arrays are indexed (row, col), as in OpenCV cv::Mat,
 *   and the sampled potential maps follow the same natural
 *   orientation: element \f$[r][c]\f$ holds the value at
 *   \f$(x, y) = (c - \mathtt{cols}/2,\ \mathtt{rows}/2 - r)\f$.
 * + imageCoordinate() and pointCoordinate() pack the (row, col)
 *   pair into a cv::Point2d as (.x, .y) = (row, col).  Beware
 *   that OpenCV reads a cv::Point as (col, row) in Mat::at(Point)
 *   and in the drawing functions (cv::circle etc.), so the pair
 *   has to be swapped explicitly when it is handed to them; cf.
 *   SimulatorModel::maskImage().  The two-argument Mat::at(i, j)
 *   takes (row, col) and needs no swap - prefer it.
 */

/** \brief Convert the Cartesian lens-plane position \a pt = (x, y)
 * to pixel indices in the image \a im, returned as the cv::Point2d
 * (.x, .y) = (row, col). */
cv::Point2d imageCoordinate( cv::Point2d pt, cv::Mat im ) ;
/** \brief Round image co-ordinates \a pt = (.x, .y) = (row, col)
 * to the pixel at which the image or map is read: half-to-even
 * with cvRound, the rounding of the historical Mat::at(Point)
 * reads (issue #262) - the one addressing convention of every
 * map and image read in the code base.
 *
 * Fractional indices must never reach Mat::at() any other way:
 * at(int, int) truncates them, and the Point_ conversion
 * operator saturate_casts - each has caused silent
 * inconsistencies where it was relied on. */
cv::Point roundPixel( cv::Point2d pt ) ;
/** \brief Bilinear sample of an 8-bit image at the fractional
 * image co-ordinates \a rc = (.x, .y) = (row, col): the 2x2 pixel
 * neighbourhood weighted by the fractional parts, blended in
 * double and rounded back to the pixel type.  The neighbour
 * beyond the edge replicates the edge pixel, like the sampled
 * maps' reads. */
uchar bilinearSample( cv::Mat const & m, cv::Point2d rc ) ;
/** \brief The colour (Vec3b) variant of bilinearSample(). */
cv::Vec3b bilinearSampleColour( cv::Mat const & m, cv::Point2d rc ) ;
/** \brief The double-map variant of bilinearSample(): a bilinear
 * read of a CV_64F map at the fractional image co-ordinates
 * \a rc = (.x, .y) = (row, col), edge-replicating like the
 * others.  The sampled lenses' maps and amplitude tables read
 * through this. */
double bilinearValue( cv::Mat const & m, cv::Point2d rc ) ;
/** \brief Convert the pixel indices \a pt = (.x, .y) = (row, col)
 * in the image \a im to the Cartesian lens-plane position (x, y). */
cv::Point2d pointCoordinate( cv::Point2d pt, cv::Mat im ) ;
/** \brief Numerical gradient of the sampled potential: the first
 * output image is \f$\partial\psi/\partial x\f$ and the second is
 * \f$\partial\psi/\partial y\f$; the scales compensate for the
 * Sobel normalisation and the mirroring of the \f$y\f$ axis.
 * The filters are applied to a transposed copy so that the pass
 * order - and hence the rounding, to which the high-order
 * Roulette amplitudes are sensitive - matches the historical
 * pipeline bit for bit; see the comment in simaux.cpp. */
void gradient(cv::InputArray, cv::OutputArray, cv::OutputArray ) ; 

