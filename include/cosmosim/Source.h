/* (C) 2024: Hans Georg Schaathun <georg@schaathun.net> */

/**
 * \file cosmosim/Source.h
 * \brief Luminous sources observed through the gravitational lens.
 * \ingroup simlib_core
 *
 * A Source draws its image into a square cv::Mat.  Concrete subclasses
 * implement different light distributions; several sources can be
 * combined into a SourceConstellation.
 */

#ifndef COSMOSIM_SOURCE_H
#define COSMOSIM_SOURCE_H

#if __has_include("opencv4/opencv2/opencv.hpp")
#include "opencv4/opencv2/opencv.hpp"
#else
#include "opencv2/opencv.hpp"
#endif

/** \brief Maximum number of member sources in a SourceConstellation. */
#define MAXCLUSTER 50

/**
 * \brief Light profiles available for the luminous sources.
 */
enum LightProfileSpec { CSIM_LIGHT_SERSIC,  /**< Sersic profile */
                        CSIM_LIGHT_GAUSSIAN /**< Gaussian profile */ };

/**
 * \brief Abstract base class for the luminous sources.
 *
 * The Source represents the distant galaxy seen through the
 * gravitational lens.  It draws its image, centred in the middle of a
 * square canvas, on demand; subclasses must override drawSource().
 */
class Source {

protected:
    cv::Mat imgApparent;
    int size ;
    int drawn ;

public:
    /**
     * \brief Construct a source drawing into a \a sz by \a sz image.
     */
    Source(int sz) ;
    /**
     * \brief Construct a source with the default image size (512).
     */
    Source() ;
    virtual ~Source();
    /**
     * \brief Draw (if not already drawn) and return the source image.
     * \return a square cv::Mat holding the image of the source.
     */
    virtual cv::Mat getImage() ;
    /** \brief A short human-readable name of the source model. */
    virtual std::string idString() ;

protected:
    /** \brief Draw the source into \a img using multiple threads. */
    virtual void drawParallel(cv::Mat &img) ;
    /** \brief Draw rows [begin, end) of the image into \a img. */
    virtual void drawSource(int begin, int end, cv::Mat &img) ;
};

/**
 * \brief A composite source made by superposing several sources.
 *
 * Up to MAXCLUSTER member sources can be added with addSource(),
 * each with its own offset from the centre of the constellation.
 */
class SourceConstellation : public Source {

   private:
       Source  *src[MAXCLUSTER] ;
       double xshift[MAXCLUSTER], yshift[MAXCLUSTER] ;
       int nsrc = 0 ;

   public:
       using Source::Source ;
       virtual ~SourceConstellation();
       /**
        * \brief Add a member source to the constellation.
        * \param src the member source (owned by the constellation)
        * \param xshift horizontal offset from the centre of the image
        * \param yshift vertical offset from the centre of the image
        */
       virtual void addSource( Source *src, double xshift, double yshift ) ;

   protected:
       /** \brief Draw all the member sources into \a img. */
       virtual void drawParallel(cv::Mat &img) ;
};

/**
 * \brief A circularly symmetric source.
 *
 * The radial light profile is either Gaussian
 * (CSIM_LIGHT_GAUSSIAN) or a Sersic profile (CSIM_LIGHT_SERSIC).
 */
class SphericalSource : public Source {

private:
    double sigma, n_sersic, luminosity;
    LightProfileSpec lightprofile;

public:
    /**
     * \brief Construct a spherical source.
     * \param sz image size (the image is \a sz by \a sz)
     * \param sigma standard deviation (Gaussian) or effective
     * radius (Sersic) of the light profile
     * \param n_sersic Sersic index (only used for CSIM_LIGHT_SERSIC)
     * \param luminosity total brightness of the source
     * \param lightprofile the light profile to use
     */
    SphericalSource(int sz,double sigma,double n_sersic,double luminosity,LightProfileSpec lightprofile) ;
    virtual std::string idString() ;

protected:
    /** \brief Draw rows [begin, end) of the source into \a img. */
    virtual void drawSource(int begin, int end, cv::Mat &img) ;
};

/**
 * \brief An elliptical source.
 *
 * The light profile is scaled by sigma1 and sigma2 along the principal
 * axes, which are rotated by the angle theta.  The radial profile is
 * Gaussian (CSIM_LIGHT_GAUSSIAN) or a Sersic profile
 * (CSIM_LIGHT_SERSIC), as for SphericalSource.
 */
class EllipsoidSource : public Source {

private:
    double sigma1, sigma2, theta ;
    double n_sersic, luminosity;
    LightProfileSpec lightprofile ;

public:
    /**
     * \brief Construct an elliptical source with default luminosity
     * (15) and Sersic index (4).
     * \param sz image size (the image is \a sz by \a sz)
     * \param sigma1 profile scale along the first principal axis
     * \param sigma2 profile scale along the second principal axis
     * \param theta orientation of the principal axes in degrees
     * \param lightprofile the light profile to use
     */
    EllipsoidSource(int sz,double sigma1,double sigma2,double theta,LightProfileSpec lightprofile) ;
    /**
     * \brief Construct an elliptical source with explicit luminosity
     * and Sersic index.
     * \param sz image size (the image is \a sz by \a sz)
     * \param sigma1 profile scale along the first principal axis
     * \param sigma2 profile scale along the second principal axis
     * \param theta orientation of the principal axes in degrees
     * \param lightprofile the light profile to use
     * \param luminosity total brightness of the source
     * \param n_sersic Sersic index
     */
    EllipsoidSource(int sz,double sigma1,double sigma2,double theta,LightProfileSpec lightprofile,double luminosity,double n_sersic) ;
    virtual std::string idString() ;

protected:
    /** \brief Draw rows [begin, end) of the source into \a img. */
    virtual void drawSource(int begin, int end, cv::Mat &img) ;
    /** \brief Draw the source into \a img. */
    virtual void drawParallel(cv::Mat &img) ;

};

/**
 * \brief A triangular source, mainly used for debugging and testing.
 */
class TriangleSource : public Source {

private:
    double sigma, theta ;

public:
    /**
     * \brief Construct a triangular source.
     * \param sz image size (the image is \a sz by \a sz)
     * \param sigma size of the triangle
     * \param theta rotation of the triangle in degrees
     */
    TriangleSource(int sz,double sigma,double theta) ;
    /**
     * \brief Construct an unrotated triangular source.
     * \param sz image size (the image is \a sz by \a sz)
     * \param sigma size of the triangle
     */
    TriangleSource(int sz,double sigma) ;

protected:
    /** \brief Not implemented for this class. */
    virtual void drawSource(int begin, int end, cv::Mat &img) ;
    /** \brief Draw the source into \a img. */
    virtual void drawParallel(cv::Mat &img) ;

};

/**
 * \brief A source using an arbitrary image file.
 *
 * The image given by filename is loaded and centred in the square
 * canvas.  This is mainly for demonstration; the test implementations
 * sport a photo of Einstein.
 */
class ImageSource : public Source {
   public:
      /**
       * \brief Construct an image source.
       * \param sz image size (the image is \a sz by \a sz)
       * \param fn path of the image file to load
       */
      ImageSource( int sz, std::string fn ) ;
      /** \brief Load (if not already loaded) and return the image. */
      virtual cv::Mat getImage() ;
   protected:
      std::string filename ;
      /** \brief Not implemented for this class. */
      virtual void drawSource(int begin, int end, cv::Mat &img) ;
};


#endif // COSMOSIM_SOURCE_H

