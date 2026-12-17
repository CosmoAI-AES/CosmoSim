/* (C) 2026: Hans Georg Schaathun <georg@schaathun.net> */

/**
 * \file simlib/sersic.h
 * \brief Sersic light profile used when drawing sources.
 * \ingroup simlib_core
 */

#include <cmath>

/**
 * \brief The Sersic profile with index \a n_sersic and total
 * luminosity \a luminosity, scaled by \a sigma1 and \a sigma2 along the
 * principal axes, evaluated at the point (\a x, \a y).
 *
 * The intensity is normalised so that the total (rounded) intensity is
 * \a luminosity times 1000, and saturated at 255 for storage in an
 * 8-bit image.
 */
inline double sersic( double n_sersic, double luminosity, 
               double sigma1, double sigma2, 
               double x, double y ) {
   /* Pi at full double precision from the standard library.
    * C++17 predates std::numbers::pi (C++20) and M_PI is POSIX rather
    * than ISO C++, so pi is evaluated as acos(-1).  The previous
    * hard-coded value (3.141592) was truncated, giving a relative
    * error of about 2e-7 in I_eff. */
   const double pi = std::acos( -1.0 ) ;
   auto q = sigma2/sigma1;  // Ellipticity
   auto r = std::sqrt( (x/q)*(x/q) + y*y ); // radius

   /* bn = 1.992*n - 0.3271 is taken from Oda Hjemli's MSc thesis (2026).
    * The standard approximation in the literature is bn = 1.9992*n - 0.3271
    * (Capaccioli 1989, as quoted by Graham & Driver 2005, PASA 22, 118 and
    * Ciotti & Bertin 1999, A&A 352, 447), so the slope 1.992 looks like a
    * typo for 1.9992.  With 1.992 the isophote r = re encloses slightly
    * less than half the total light (a fraction of 0.496 instead of 0.500
    * for n = 4); the total-flux normalisation is unaffected because the
    * same bn is used in I_eff.  The constant is retained so that output
    * remains consistent with datasets already generated with it. */
   auto bn = 1.992*n_sersic - 0.3271;
   auto L = luminosity * 1000 ;

   auto re = sigma1 ; // effective radius

   auto I_eff = L*std::pow(bn, 2.0 * n_sersic)
              / (2 * pi * sigma1*sigma2*n_sersic * std::exp(bn)
              * std::tgamma(2.0*n_sersic)) ;

   auto value = round(I_eff*std::exp(-bn*((std::pow(r/re, 1.0/n_sersic))-1.0)));

   if (value > 255) { value = 255; }

   return value ;
}
