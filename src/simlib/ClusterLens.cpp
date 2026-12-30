/* (C) 2023: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Lens.h"
#include "simaux.h"

ClusterLens::ClusterLens() { 
   if (DEBUG>1) std::cout << "[ClusterLens] init " << this->idString() << "\n" ;
}

ClusterLens::~ClusterLens() { 
   if (DEBUG>1) std::cout << "[ClusterLens] destructing " << this->idString() << "\n" ;
}

void ClusterLens::addLens( PsiFunctionLens *l, double x, double y ) {
   if (DEBUG) std::cout << "[ClusterLens::addLens] (" << x << ", " << y << ")\n" ;
   this->xshift[this->nlens] = x ;
   this->yshift[this->nlens] = y ;
   this->lens[this->nlens++] = l ;
}

double ClusterLens::psiValue( double x, double y ) const { 
   int i ;
   double r = 0 ;
   for ( i=0 ; i<this->nlens ; ++i ) {
      r += this->lens[i]->psiValue( x-this->xshift[i], y-this->yshift[i] ) ;
   }
   return r ;
}
double ClusterLens::psiXvalue( double x, double y ) const {
   int i ;
   double r = 0 ;
   for ( i=0 ; i<this->nlens ; ++i ) {
      double x1=x-this->xshift[i], 
             y1=y-this->yshift[i]  ;
      r += this->lens[i]->psiXvalue( x1, y1 ) ;
   }
   return r ;
}
double ClusterLens::psiYvalue( double x, double y ) const { 
   int i ;
   double r = 0 ;
   for ( i=0 ; i<this->nlens ; ++i ) {
      r += this->lens[i]->psiYvalue( x-this->xshift[i], y-this->yshift[i] ) ;
   }
   return r ;
}
double ClusterLens::psiXXvalue( double x, double y ) const { 
   int i ;
   double r = 0 ;
   for ( i=0 ; i<this->nlens ; ++i ) {
      r += this->lens[i]->psiXXvalue( x-this->xshift[i], y-this->yshift[i] ) ;
   }
   return r ;
}
double ClusterLens::psiXYvalue( double x, double y ) const { 
   int i ;
   double r = 0 ;
   for ( i=0 ; i<this->nlens ; ++i ) {
      r += this->lens[i]->psiXYvalue( x-this->xshift[i], y-this->yshift[i] ) ;
   }
   return r ;
}
double ClusterLens::psiYYvalue( double x, double y ) const { 
   int i ;
   double r = 0 ;
   for ( i=0 ; i<this->nlens ; ++i ) {
      r += this->lens[i]->psiYYvalue( x-this->xshift[i], y-this->yshift[i] ) ;
   }
   return r ;
}
void ClusterLens::calculateAlphaBeta( cv::Point2d xi, int nterms ) {
   if (DEBUG) std::cout 
              << "[ClusterLens->calculateAlphaBeta()] " << nterms << "; " 
              << xi << "\n"  ;

   for (int m = 0; m <= nterms; m++){
         for (int s = 0; s <= (m+1); s++){
            alphas_val.at(m, s) = 0 ;
            betas_val.at(m, s) = 0 ;
         }
   }
   for ( int i=0 ; i<this->nlens ; ++i ) {
       /* The member potential is centred at (xshift[i],yshift[i]), so its
        * amplitudes have to be evaluated at the reference point relative
        * to the member centre, cf. psiValue() and getAlpha(). */
       this->lens[i]->calculateAlphaBeta(
             xi - cv::Point2d( xshift[i], yshift[i] ), nterms ) ;
       for (int m = 0; m <= nterms; m++){
         /* Amplitudes vanish for even m+s, cf. the roulette definition,
          * and calculateAlphaBeta() only fills the slots with odd m+s.
          * Summing only these slots avoids reading the other slots. */
         for (int s = (m+1)%2; s <= (m+1); s+=2){
            alphas_val.at(m, s) += this->lens[i]->getAlphaXi(m,s) ;
            betas_val.at(m, s) += this->lens[i]->getBetaXi(m,s) ;
         }
       }
   }
}
double ClusterLens::getAlpha( cv::Point2d xi, int m, int s ) {
   int i ;
   double r = 0 ;
   for ( i=0 ; i<this->nlens ; ++i ) {
      r += this->lens[i]->getAlpha( xi - cv::Point2d( xshift[i], yshift[i] ), m, s ) ;
   }
   return r ;
}
double ClusterLens::getBeta( cv::Point2d xi, int m, int s ) {
   int i ;
   double r = 0 ;
   for ( i=0 ; i<this->nlens ; ++i ) {
      r += this->lens[i]->getBeta( xi - cv::Point2d( xshift[i], yshift[i] ), m, s ) ;
   }
   return r ;
}

std::string ClusterLens::idString() {
   return "ClusterLens" ;
};

double ClusterLens::getAlphaXi( int m, int s ) {
   return alphas_val.get(m, s) ;
}
double ClusterLens::getBetaXi( int m, int s ) {
   return betas_val.get(m, s) ;
}
