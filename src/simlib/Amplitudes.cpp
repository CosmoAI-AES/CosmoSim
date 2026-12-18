/* (C) 2026: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Lens.h"
#include "simaux.h"

#include <symengine/parser.h>
#include <fstream>
#include <stdexcept>

Amplitudes::Amplitudes( std::string fn ) :
     filename(fn)
{ 
    auto x = SymEngine::symbol("x");
    auto y = SymEngine::symbol("y");
    auto g = SymEngine::symbol("g"); /* Einstein Radius */
    auto f = SymEngine::symbol("f"); /* Ellipse Ratio */
    auto p = SymEngine::symbol("p"); /* theta  */

    std::ifstream input;

    if ( filename.compare("nosuchfile") == 0 )  return ;

    input.open(filename);

    if (!input.is_open()) {
        throw std::runtime_error("Could not open file: " + filename);
    } else {
        if (DEBUG) std::cout 
           << "[Amplitudes] opened file " << filename << "\n" ;
    }

    while (input) {
        std::string m, s;
        std::string alpha;
        std::string beta;
        std::getline(input, m, ':');
        std::getline(input, s, ':');
        std::getline(input, alpha, ':');
        std::getline(input, beta);
        if (input) {
            auto alpha_sym = SymEngine::parse(alpha);
            auto beta_sym = SymEngine::parse(beta);
            int mi = std::stoi(m), si = std::stoi(s);
            alphas_l[mi][si].init({x, y, g, f, p}, *alpha_sym);
            betas_l[mi][si].init({x, y, g, f, p}, *beta_sym);
            defined[mi][si] = true ;
            if ( mi > maxorder ) maxorder = mi ;
        }
    }

    if (DEBUG) std::cout << "[Amplitudes] " << filename
                        << " defines orders up to m=" << maxorder << "\n" ;

    if (DEBUG>1) std::cout << "[Amplitudes] init " << filename << "\n" ;

}

Amplitudes::~Amplitudes() { 
   if (DEBUG>1) std::cout << "[Amplitudes] destructing " << filename << "\n" ;
}

int Amplitudes::getMaxOrder() const {
   return maxorder ;
}

bool Amplitudes::isDefined( int m, int s ) const {
   return ( m >= 0 && m <= 200 ) && ( s >= 0 && s <= 201 )
          && defined[m][s] ;
}

double Amplitudes::alpha( cv::Point2d xi, int m, int s, double einsteinR, double ellipseratio, double theta ) {
   if ( !isDefined(m,s) ) {
      throw std::out_of_range(
            "Amplitudes file " + filename + " does not define alpha("
            + std::to_string(m) + "," + std::to_string(s)
            + "); highest order is " + std::to_string(maxorder) ) ;
   }
   return alphas_l[m][s].call({xi.x, xi.y, einsteinR, ellipseratio, theta});
}
double Amplitudes::beta( cv::Point2d xi, int m, int s, double einsteinR, double ellipseratio, double theta ) {
   if ( !isDefined(m,s) ) {
      throw std::out_of_range(
            "Amplitudes file " + filename + " does not define beta("
            + std::to_string(m) + "," + std::to_string(s)
            + "); highest order is " + std::to_string(maxorder) ) ;
   }
   return betas_l[m][s].call({xi.x, xi.y, einsteinR, ellipseratio, theta});
}
