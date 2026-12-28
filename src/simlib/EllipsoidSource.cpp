/* (C) 2022: Hans Georg Schaathun <georg@schaathun.net> */

#include "cosmosim/Simulator.h"
#include "sersic.h"
#include <omp.h>
#include <stdexcept>

EllipsoidSource::EllipsoidSource( int sz, double sig1, double sig2, double thet, LightProfileSpec lightprf, double luminosity, double nsersic) :
        sigma1(sig1),
        sigma2(sig2),
        theta(thet),
        lightprofile(lightprf),
        luminosity(luminosity),
        n_sersic(nsersic),
        Source::Source(sz)
{ if (DEBUG) std::cout << "[EllipsoidSource] sz=" << sz
                       << "; sigma1=" << sig1
                       << "; sigma2=" << sig2
                       << "; theta=" << thet
                       << "; lightprf=" << lightprf
		       << std::endl ;
}
EllipsoidSource::EllipsoidSource( int sz, double sig1, double sig2, double thet, LightProfileSpec lightprf) :
        sigma1(sig1),
        sigma2(sig2),
        theta(thet),
        lightprofile(lightprf),
        luminosity(15),
        n_sersic(4),
        Source::Source(sz)
{ if (DEBUG) std::cout << "[EllipsoidSource] sz=" << sz
                       << "; sigma1=" << sig1
                       << "; sigma2=" << sig2
                       << "; theta=" << thet
                       << "; luminosity=" << luminosity
                       << "; n_sersic=" << n_sersic
                       << "; lightprf=" << lightprf
		       << std::endl ;
}

std::string EllipsoidSource::idString() {
   return "Ellipsoid  Source" ;
};

/* Draw the source image.  The sourceSize is interpreted as the standard deviation in a Sersic or Gaussian distribution */
void EllipsoidSource::drawSource(cv::Mat& dst) {
    #pragma omp parallel for schedule(static)
    for (int row = 0; row < dst.rows; row++) {
        for (int col = 0; col < dst.cols; col++) {
            int x = col - dst.cols/2;
            int y = row - dst.rows/2;
            if (lightprofile == LightProfileSpec::CSIM_LIGHT_GAUSSIAN) {
              auto value = (uchar) round (
		    255 * exp( 0.5*(-(x*x)/(sigma1*sigma1) 
			  - (y*y)/(sigma2*sigma2) ) ) );
              dst.at<uchar>(row, col) = value;
            } else if (lightprofile == LightProfileSpec::CSIM_LIGHT_SERSIC) {
	      dst.at<uchar>(row, col) =
                   sersic( n_sersic, luminosity, sigma1, sigma2, x, y ) ;
            }  else {
	       throw std::runtime_error( "Unknown light profile." );
	    }
        }
    }
}

/* drawParallel() draws the source image via drawSource() (which
 * owns its parallelism) and then rotates the canvas to the
 * source orientation - the rotation must run once after the
 * full image is drawn, so it lives here rather than inside
 * drawSource(). */
void EllipsoidSource::drawParallel(cv::Mat& dst){
    drawSource( dst ) ;
    cv::Mat rot = cv::getRotationMatrix2D( cv::Point(dst.rows/2, dst.cols/2), theta*180/PI, 1);
    cv::warpAffine(dst, dst, rot, dst.size());    // crop distorted image
}

