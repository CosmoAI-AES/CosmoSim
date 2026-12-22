/* (C) 2026: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Lens.h"
#include "simaux.h"

#include <symengine/parser.h>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <cmath>

/* Exact rational "p/q" (or plain integer) as written in the term-table
 * format; converted to double.  The conversion rounds only when the
 * rational is not exactly representable - the table files written by
 * fastsie hold values that are (they are exact renderings of the
 * generator's coefficients), so nothing is lost. */
static double parseRational( const std::string &tok ) {
    auto slash = tok.find( '/' ) ;
    if ( slash == std::string::npos ) return std::stod( tok ) ;
    long long num = std::stoll( tok.substr( 0, slash ) ) ;
    long long den = std::stoll( tok.substr( slash + 1 ) ) ;
    return static_cast<double>( num ) / static_cast<double>( den ) ;
}

/* Non-negative integer power by repeated multiplication; the term
 * tables only use small exponents. */
static double ipow( double b, int e ) {
    double r = 1.0 ;
    while ( e-- > 0 ) r *= b ;
    return r ;
}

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

    /* Term-table files are recognised by their leading comment header
     * (fastsie --tables always writes one); expression files start
     * directly with a data line. */
    int first = input.peek() ;
    if ( first == '#' || first == 'o' ) {
        isTable = true ;
        loadTables( input ) ;
        if (DEBUG) std::cout << "[Amplitudes] " << filename
                            << " term tables define orders up to m="
                            << maxorder << "\n" ;
        return ;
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

/* *** Term-table format (SIE, fastsie --tables) *** */

void Amplitudes::loadTables( std::ifstream &input ) {
    std::string line ;
    while ( std::getline( input, line ) ) {
        if ( line.empty() || line[0] == '#' ) continue ;
        std::istringstream is( line ) ;
        std::string tag ;
        is >> tag ;
        if ( tag == "order" ) {
            /* The order line documents the file; maxorder is taken
             * from the amp blocks so that isDefined() cannot report
             * pairs the file does not actually carry. */
        } else if ( tag == "psi" ) {
            int i, j, nt ;
            is >> i >> j >> nt ;
            auto &terms = psiTerms[ {i, j} ] ;
            terms.clear() ;
            for ( int k = 0; k < nt && std::getline( input, line ); ++k ) {
                std::istringstream ts( line ) ;
                std::string cs ;
                PsiTerm t ;
                ts >> cs ;
                t.c = parseRational( cs ) ;
                for ( int d = 0; d < 8; ++d ) ts >> t.e[d] ;
                terms.push_back( t ) ;
            }
        } else if ( tag == "amp" ) {
            int m, s, nt ;
            std::string gs ;
            is >> m >> s >> gs >> nt ;
            if ( m < 0 || m > 200 || s < 0 || s > 201 ) {
                throw std::out_of_range(
                    "Amplitudes table file " + filename
                    + ": amplitude index out of range ("
                    + std::to_string( m ) + "," + std::to_string( s )
                    + ")" ) ;
            }
            gammaTab[m][s] = parseRational( gs ) ;
            auto &terms = ampTerms[m][s] ;
            terms.clear() ;
            for ( int k = 0; k < nt && std::getline( input, line ); ++k ) {
                std::istringstream ts( line ) ;
                AmpTerm t ;
                ts >> t.cre >> t.cim >> t.i >> t.j ;
                terms.push_back( t ) ;
            }
            defined[m][s] = true ;
            if ( m > maxorder ) maxorder = m ;
        } else {
            throw std::runtime_error( "Amplitudes table file " + filename
                    + ": unrecognised tag '" + tag + "'" ) ;
        }
    }
}

double Amplitudes::psiTable( int i, int j, double x, double y,
        double x1, double y1, double f, double f1, double r,
        double r1, double g, double theta ) const {
    int d = i + j ;
    if ( d == 1 ) {
        /* First-order derivatives from Theorem 1, as in
         * fastsie.symdiff(); not tabulated. */
        double prf1 = g * std::sqrt( f ) / f1 ;
        double A = std::asinh( ( f1 / f ) * x1 / r ) ;
        double B = std::asin( f1 * y1 / r ) ;
        if ( i == 1 )   /* (1, 0) */
            return prf1 * ( std::cos( theta ) * A
                            - std::sin( theta ) * B ) ;
        else            /* (0, 1) */
            return prf1 * ( std::sin( theta ) * A
                            + std::cos( theta ) * B ) ;
    }
    auto it = psiTerms.find( {i, j} ) ;
    if ( it == psiTerms.end() ) {
        throw std::out_of_range(
            "Amplitudes table file " + filename
            + " does not define psi^(" + std::to_string( i ) + ","
            + std::to_string( j ) + ")" ) ;
    }
    double sum = 0.0 ;
    for ( const PsiTerm &t : it->second ) {
        sum += t.c
             * ipow( x,  t.e[0] ) * ipow( y,  t.e[1] )
             * ipow( x1, t.e[2] ) * ipow( y1, t.e[3] )
             * ipow( f,  t.e[4] ) * ipow( f1, t.e[5] )
             * ipow( r,  t.e[6] ) * ipow( r1, t.e[7] ) ;
    }
    return g * std::sqrt( f ) * sum / ipow( r * r * r1, 2 * d - 3 ) ;
}

double Amplitudes::ampTable( bool isBeta, cv::Point2d xi, int m, int s,
        double einsteinR, double ellipseratio, double theta ) const {
    double x = xi.x, y = xi.y ;
    double f = ellipseratio ;
    double ct = std::cos( theta ), st = std::sin( theta ) ;
    double x1 = ct * x + st * y ;
    double y1 = -st * x + ct * y ;
    double r  = std::sqrt( x * x + y * y ) ;
    double f1 = std::sqrt( 1.0 - f * f ) ;
    double r1 = std::sqrt( x1 * x1 + f * f * y1 * y1 ) ;
    double sum = 0.0 ;
    for ( const AmpTerm &t : ampTerms[m][s] ) {
        double c = isBeta ? t.cim : t.cre ;
        sum += c * gammaTab[m][s]
             * psiTable( t.i, t.j, x, y, x1, y1, f, f1, r, r1,
                         einsteinR, theta ) ;
    }
    return sum ;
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
   if ( isTable ) {
      return ampTable( false, xi, m, s, einsteinR, ellipseratio, theta ) ;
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
   if ( isTable ) {
      return ampTable( true, xi, m, s, einsteinR, ellipseratio, theta ) ;
   }
   return betas_l[m][s].call({xi.x, xi.y, einsteinR, ellipseratio, theta});
}
