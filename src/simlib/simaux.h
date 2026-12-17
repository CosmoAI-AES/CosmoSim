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

/** \brief Convert the image (mathematical) position \a pt to pixel
 * coordinates in the image \a im. */
cv::Point2d pointCoordinate( cv::Point2d pt, cv::Mat im ) ;
/** \brief Convert the pixel position \a pt to image (mathematical)
 * coordinates in the image \a im. */
cv::Point2d imageCoordinate( cv::Point2d pt, cv::Mat im ) ;
/** \brief Numerical gradient of the input image, returned as the two
 * output images (x and y components). */
void gradient(cv::InputArray, cv::OutputArray, cv::OutputArray ) ; 

