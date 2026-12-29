/* (C) 2023: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Lens.h"
#include "simaux.h"
#include <omp.h>

SampledPsiFunctionLens::SampledPsiFunctionLens( PsiFunctionLens *psilens ) :
  SampledPsiFunctionLens(psilens, 512) {}
SampledPsiFunctionLens::SampledPsiFunctionLens( PsiFunctionLens *psilens, int size ) {
   lens = psilens ;
   this->updatePsi( cv::Size( size, size ) ) ;
   if (DEBUG>1) std::cout << "[SampledPsiFunctionLens] init " << this->idString() << "\n" ;
}

void SampledPsiFunctionLens::updatePsi( cv::Size size ) { 

   int nrows = size.height ;
   int ncols = size.width ;

   if (DEBUG) std::cout << "[SampledPsiFunctionLens] updatePsi (size=" << size << ")\n" ;

   psi = cv::Mat::zeros(size, CV_64F );

   /* Each grid cell is written by exactly one thread - rows are
    * distributed statically over the threads and every (i,j) is
    * visited once - and psiValue() is a const, pure evaluation of
    * the wrapped lens, so there are no races and the grid does not
    * depend on the thread count.  The region runs during
    * construction (updatePsi) with no Python API inside, so the GIL
    * is not at issue. */
   #pragma omp parallel for schedule(static)
   for ( int i=0 ; i<nrows ; ++i ) {
      for ( int j=0 ; j<ncols ; ++j ) {
         cv::Point2d ij( i, j ) ;
         cv::Point2d xy = pointCoordinate( ij, psi ) ;
	 /* Mat::at(Point) reads the cv::Point as (col, row), so
	  * writing the (row, col) pair from the loop transposes the
	  * map: element [r][c] ends up holding the potential at
	  * (x, y) = (r - cols/2, rows/2 - c).  Every SampledLens
	  * reader uses the same transposing access, and gradient()
	  * differentiates along the transposed axes; cf. simaux.h.
	  * This is where the storage convention is set. */
	 psi.at<double>( ij ) = lens->psiValue( xy.x, xy.y ) ;
      }
   }

   gradient( psi, psiX, psiY ) ;
   updateDerivatives( ) ;

   if (DEBUG) std::cout << "[SampledPsiFunctionLens] (" << size << ") updatePsi() returns\n" ;
   return ; 
}
double SampledPsiFunctionLens::criticalXi( double phi ) const {
   return lens->criticalXi( phi ) ;
}
cv::Point2d SampledPsiFunctionLens::caustic( double phi ) const {
   return lens->caustic( phi ) ;
}
