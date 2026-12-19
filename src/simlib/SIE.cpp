/* (C) 2024: Hans Georg Schaathun <georg@schaathun.net> */
/* Implementation of the derivatives as developed on
 * https://cosmoai-aes.github.io/math/SIE
 */

#include "cosmosim/Lens.h"
#include "simaux.h"

SIE::SIE() { 
    if (DEBUG>1) std::cout << "[SIE] init " << this->idString() << "\n" ;
}

SIE::~SIE() { 
    if (DEBUG>1) {
       std::cout << "[SIE] destructing " << idString() << "\n" ;
       std::cout.flush();
    }
}

std::string SIE::idString() {
    return "SIE" ;
};


SIE::TransformParams SIE::computeTransformParams( double x, double y ) const {
    TransformParams params;
    
    params.f_prime = sqrt(1 - ellipseratio * ellipseratio);
    params.sqrt_f_over_f_prime = sqrt(ellipseratio) / params.f_prime;
    
    double radius = sqrt(x * x + y * y);
    double orientation_rad = orientation * PI / 180;
    params.cos_orientation = cos(orientation_rad);
    params.sin_orientation = sin(orientation_rad);
    
    // Transform to lens-aligned coordinate system
    params.x_prime = (params.cos_orientation * x + params.sin_orientation * y) / radius;
    params.y_prime = (-params.sin_orientation * x + params.cos_orientation * y) / radius;
    
    // Scale by ellipse parameters
    params.x_prime *= params.f_prime / ellipseratio;
    params.y_prime *= params.f_prime;
    
    return params;
}


double SIE::psifunctionPolar( double radius, double angle ) const {
    /* ellipseratio = f */

    if ( ellipseratio >= 1 || ellipseratio <= 0 ) {
       std::cerr << "psiFunctionPolar - einsteinR = " << einsteinR << "\n" ;
       std::cerr << "psiFunctionPolar - ellipseratio = " << ellipseratio << 
          "\nException!\n" ;
       throw std::logic_error("ellipseratio has to be in the (0,1) interval") ;
    }
    double f_prime = sqrt(1 - ellipseratio * ellipseratio);
    double sqrt_f_over_f_prime = sqrt(ellipseratio) / f_prime;
    
    double orientation_rad = orientation * PI / 180;
    double x = cos(angle - orientation_rad);
    double y = sin(angle - orientation_rad);

    return einsteinR * sqrt_f_over_f_prime * radius * (
           y * asin(f_prime * y) +
           x * asinh(x * f_prime / ellipseratio)
    );
}


double SIE::psiValue( double x, double y ) const {
    double angle = (x == 0) ? signf(y) * PI / 2 : atan2(y, x);
    double radius = sqrt(x * x + y * y);
    return psifunctionPolar(radius, angle);
}


double SIE::psiXvalue( double x, double y ) const {
    auto params = computeTransformParams(x, y);
    return einsteinR * params.sqrt_f_over_f_prime * 
           (params.cos_orientation * asinh(params.x_prime) - 
            params.sin_orientation * asin(params.y_prime));
}


double SIE::psiYvalue( double x, double y ) const {
    auto params = computeTransformParams(x, y);
    return einsteinR * params.sqrt_f_over_f_prime * 
           (params.sin_orientation * asinh(params.x_prime) + 
            params.cos_orientation * asin(params.y_prime));
}


/* Second derivatives in the closed form of the cosmowiki
 * (lemma-sie-second), with R = sqrt(x^2+y^2) and
 * R' = sqrt(x_r^2 + f^2 y_r^2) in the frame rotated by the
 * orientation:
 *   psi_xx = xi0 sqrt(f) y^2 / (R^2 R'),
 *   psi_xy = -xi0 sqrt(f) x y / (R^2 R'),
 *   psi_yy = xi0 sqrt(f) x^2 / (R^2 R') .
 */
double SIE::psiXXvalue( double x, double y ) const {
    double orientation_rad = orientation * PI / 180;
    double cos_o = cos(orientation_rad), sin_o = sin(orientation_rad);
    double xr = cos_o*x + sin_o*y ;
    double yr = -sin_o*x + cos_o*y ;
    double R2 = x*x + y*y ;
    double Rp = sqrt( xr*xr + ellipseratio*ellipseratio*yr*yr ) ;
    return einsteinR * sqrt(ellipseratio) * y*y / ( R2 * Rp ) ;
}
double SIE::psiXYvalue( double x, double y ) const {
    double orientation_rad = orientation * PI / 180;
    double cos_o = cos(orientation_rad), sin_o = sin(orientation_rad);
    double xr = cos_o*x + sin_o*y ;
    double yr = -sin_o*x + cos_o*y ;
    double R2 = x*x + y*y ;
    double Rp = sqrt( xr*xr + ellipseratio*ellipseratio*yr*yr ) ;
    return -einsteinR * sqrt(ellipseratio) * x*y / ( R2 * Rp ) ;
}
double SIE::psiYYvalue( double x, double y ) const {
    double orientation_rad = orientation * PI / 180;
    double cos_o = cos(orientation_rad), sin_o = sin(orientation_rad);
    double xr = cos_o*x + sin_o*y ;
    double yr = -sin_o*x + cos_o*y ;
    double R2 = x*x + y*y ;
    double Rp = sqrt( xr*xr + ellipseratio*ellipseratio*yr*yr ) ;
    return einsteinR * sqrt(ellipseratio) * x*x / ( R2 * Rp ) ;
}


double SIE::criticalXi( double phi ) const {
    double cos_phi = cos(phi);
    double sin_phi = sin(phi);
    double orientation_rad = orientation * PI / 180;
    double cos_diff = cos(phi - orientation_rad);
    double sin_diff = sin(phi - orientation_rad);
    
    double f = ellipseratio;
    double critical_radius = sqrt(f) * einsteinR;
    critical_radius /= sqrt(cos_diff * cos_diff + f * f * sin_diff * sin_diff);
    return critical_radius;
}


cv::Point2d SIE::caustic( double phi ) const {
    double f = ellipseratio;
    double f_prime = sqrt(1 - f * f);
    double sqrt_f = sqrt(f);
    double sqrt_f_over_f_prime = sqrt_f / f_prime;
    
    double orientation_rad = orientation * PI / 180;
    double cos_diff = cos(phi - orientation_rad);
    double sin_diff = sin(phi - orientation_rad);
    
    cv::Point2d p1(cos_diff, sin_diff);
    cv::Point2d p2(asinh(f_prime * cos_diff / f), asin(f_prime * sin_diff));
    p2 /= f_prime;
    p1 /= sqrt(cos_diff * cos_diff + f * f * sin_diff * sin_diff);
    p1 -= p2;
    
    double cos_orientation = cos(orientation_rad);
    double sin_orientation = sin(orientation_rad);
    
    cv::Point2d transformed(
        p1.x * cos_orientation - p1.y * sin_orientation,
        p1.x * sin_orientation + p1.y * cos_orientation
    );
    return transformed * einsteinR * sqrt_f;
}
