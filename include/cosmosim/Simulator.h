#ifndef COSMOSIM_H
#define COSMOSIM_H

#include "Source.h"
#include "Lens.h"

#if __has_include("opencv4/opencv2/opencv.hpp")
#include "opencv4/opencv2/opencv.hpp"
#else
#include "opencv2/opencv.hpp"
#endif

#define PI 3.14159265358979323846

/**
 * \file cosmosim/Simulator.h
 * \brief Simulation models producing gravitationally lensed images.
 * \ingroup simlib_core
 *
 * A SimulatorModel combines a Source and a Lens and generates the
 * gravitationally distorted image.  Two implementations are provided:
 * RouletteModel (the Roulettes approximation, see cosmosim/Roulette.h)
 * and RaytraceModel (exact ray tracing).
 */

/** \brief Global debug level.  0 disables debug output; higher values
 * give increasingly verbose messages. */
extern int debug ;
#ifndef DEBUG
#  define DEBUG debug
#endif

/**
 * \brief Base class for the simulation models.
 *
 * A simulation model combines a Source (the observed light source) and
 * a Lens (the gravitational lens) and produces the gravitationally
 * distorted image.  The source position \f$\eta\f$ is given in the
 * source plane; the corresponding reference point \f$\xi\f$ in the lens
 * plane is found by solving the lens equation, and the image is
 * distorted around this point.  Subclasses implement the distortion:
 * RouletteModel uses the Roulettes approximation and RaytraceModel
 * traces every pixel through the lens equation.
 */
class SimulatorModel {
private:
    cv::Point2d eta = cv::Point2d(0,0);  // Actual position in the source plane
    cv::Point2d nu = cv::Point2d(0,0);   // Apparent position in the source plane

    cv::Point2d referenceXi = cv::Point2d(0,0) ;   // Local origin in the lens plane

protected:
    cv::Point2d etaOffset = cv::Point2d(0,0) ;
        // Offset in the source plane resulting from moving xi

    virtual void updateInner();
    cv::Mat imgDistorted, imgDistorted2 ;

    /** \brief Distort \a src into \a dst.  Called once per image
     * by updateInner(); implementations own their parallelism
     * (their row loops run under `parallel for`) and restrict
     * themselves to the relevant row window (e.g. the mask
     * window).  The default implements the roulette formalism
     * via getDistortedPos(). */
    virtual void distort(const cv::Mat &src, cv::Mat &dst);
    virtual void undistort(const cv::Mat &src, cv::Mat &dst);

    Source *source = NULL ;
    Lens *lens = NULL ;
    int nterms;
    double maskRadius=0 ;

    double getPhi() const ; // polar angle of source position

    int bgcolour = 0;

    bool maskMode = false ;
    double getMaskRadius() const ;
    void setNu( cv::Point2d ) ;
    void setXi( cv::Point2d ) ;

    /** \brief Recalculate the reference position \f$\nu\f$ and \f$\xi\f$
     * for the current source position, by solving the lens equation.
     * The base implementation delegates to Lens::getXi(), which may
     * throw when the apparent position is undefined (a source exactly
     * behind the lens); RaytraceModel overrides it to tolerate that
     * case, since the raytraced image does not depend on \f$\xi\f$. */
    virtual void updateApparentAbs() ;
    /** \brief Ask the lens to calculate and cache the Roulette
     * amplitudes for the reference point; does nothing when no lens
     * is set.  RaytraceModel overrides it to do nothing - ray
     * tracing never reads the amplitudes - and serves amplitude
     * requests lazily through ensureAlphaBeta() instead. */
    virtual void calculateAlphaBeta() ;
    /** \brief The source-plane position observed at the polar
     * coordinates (\a r, \a theta) relative to the reference point;
     * helper for the distortion implemented by subclasses.
     * \throws NotImplemented in the base class. */
    virtual cv::Point2d getDistortedPos(double r, double theta) const ;

    double getXiAbs() const ;
    double getEtaSquare() const ;

    /** \brief True when the Roulette amplitudes are cached for the
     * current reference point: set by calculateAlphaBeta(), reset
     * whenever the reference point moves.  Used by ensureAlphaBeta()
     * to compute the amplitudes only on demand. */
    bool alphasReady = false ;
    /** \brief True when the reference point \f$\xi\f$ is a genuine
     * solution of the lens equation.  RaytraceModel sets this to
     * false when the apparent position is undefined (a source
     * exactly behind the lens) and the reference falls back to
     * \f$\eta\f$; ensureAlphaBeta() warns before anchoring
     * amplitudes on such a degenerate reference point. */
    bool referenceDefined = true ;

public:
    SimulatorModel();
    virtual ~SimulatorModel();
    /**
     * \brief The offset in the source plane resulting from moving the
     * reference point: the difference between the source position and
     * the source-plane image of the reference point \f$\xi\f$.
     */
    cv::Point2d getOffset( ) ;
    /**
     * \brief The source position measured relative to the lens-plane
     * position \a xi1, i.e. \f$\eta - \xi_1\f$.
     */
    cv::Point2d getRelativeEta( cv::Point2d xi1 ) ;
    /**
     * \brief Python-friendly wrapper for getRelativeEta(), taking the
     * coordinates (\a x, \a y) as doubles.
     */
    cv::Point2d getRelativeEtaPy( double x, double y ) ;

    /**
     * \brief Recalculate the distorted image from the current source,
     * lens, and positions.
     */
    void update();
    /**
     * \brief Set the reference point \a xi in the lens plane, then
     * recalculate the distorted image.
     */
    void update( cv::Point2d xi );

    /* Getters (images) */
    /** \brief The actual (undistorted) source image, centred on the
     * source position \f$\eta\f$. */
    cv::Mat getActual() const ;
    /** \brief The apparent source image, as drawn by the Source. */
    virtual cv::Mat getApparent() const ;
    /** \brief The gravitationally distorted (lensed) image. */
    cv::Mat getDistorted() const ;

    /* Getters (Parameters) */
    /** \brief The actual source position \f$\eta\f$ in the source plane. */
    cv::Point2d getEta() const ;
    /** \brief The reference (apparent) position \f$\nu\f$; the
     * corresponding reference point in the lens plane is getXi(). */
    cv::Point2d getNu() const ;
    /** \brief The reference point \f$\xi\f$ in the lens plane around
     * which the image is distorted. */
    cv::Point2d getXi() const ;
    /** \brief Make sure the Roulette amplitudes are cached for the
     * current reference point, computing them at \f$\xi\f$ if
     * needed.  Models that do not compute the amplitudes during
     * update() (RaytraceModel) serve amplitude requests through
     * this; for models that do (RouletteModel), it is a no-op. */
    void ensureAlphaBeta() ;

    /* Setters */
    /** \brief Set the gravitational lens model. */
    virtual void setLens( Lens* lens ) ;

    /**
     * \brief Set the actual source position \f$\eta\f$ using Cartesian
     * coordinates.
     */
    void setXY(double x, double y) ;
    /**
     * \brief Set the actual source position \f$\eta\f$ using polar
     * coordinates.
     * \param R radial distance from the origin
     * \param theta polar angle in degrees
     */
    void setPolar(double R, double theta) ;
    /**
     * \brief Set the highest Roulette order \a n used in the Roulettes
     * expansion.
     */
    void setNterms(int n);
    /** \brief Set the light source. */
    void setSource(Source* src) ;
    // void setLightProfile( LightProfileSpec );

    /**
     * \brief Centre the distorted image in the canvas (used by the
     * `-C` option of the command line interface).
     */
    void setCentred( bool centred ) ;
    /** \brief Enable/disable masking of the image outside the mask radius. */
    void setMaskMode( bool mode ) ;
    /** \brief Set the background colour (greyscale value) used for
     * pixels outside the mask. */
    void setBGColour( int colour ) ;

    /* Masking */
    /**
     * \brief Set the radius of the mask; the default is the distance
     * \f$|\xi|\f$ of the reference point from the origin.
     */
    void setMaskRadius( double radius ) ;
    /** \brief Paint the area outside the mask black. */
    void maskImage( ) ;
    /** \brief Paint the area outside \a scale times the mask radius
     * black. */
    void maskImage( double scale ) ;
    /** \brief Draw the outline of the mask on the distorted image. */
    void markMask( ) ;
    /** \brief Draw the outline of the mask on the given image. */
    void markMask( cv::InputOutputArray img ) ;
    /** \brief Paint the area outside \a scale times the mask radius
     * black on the given image. */
    void maskImage( cv::InputOutputArray img, double scale ) ;

    /* Critical Curves and Caustics */
    /** \brief An image highlighting the critical curve of the lens. */
    cv::Mat getCritical() ;
    /** \brief Draw the critical curve on the given image. */
    void drawCritical( cv::Mat img ) ;
    /** \brief Draw the caustics on the given image. */
    void drawCaustics( cv::Mat img ) ;

};

/**
 * \brief Simulation model based on exact ray tracing.
 *
 * Every pixel of the distorted image is traced back through the lens
 * equation to find its source-plane position, as opposed to the
 * Roulettes approximation used by RouletteModel.
 *
 * The raytraced image does not depend on the reference point
 * \f$\xi\f$: distort() maps each pixel through the lens equation
 * using the source position \f$\eta\f$ and the deflection field
 * only.  The reference point is still computed for the base-class
 * API (getNu(), getOffset(), the CLI metadata), but when the
 * apparent position is undefined - a source exactly behind the
 * lens, where the image is an Einstein ring and Lens::getXi() may
 * throw - updateApparentAbs() falls back to \f$\nu = \eta\f$ and the
 * simulation proceeds (issue #261).  RouletteModel inherits the
 * exception and keeps failing, as the series cannot be anchored on
 * the singularity.
 *
 * The Roulette amplitudes are never used for the ray tracing, so
 * calculateAlphaBeta() does nothing and the amplitudes are computed
 * on demand, at the reference point, when a caller asks for them
 * through ensureAlphaBeta().
 */
class RaytraceModel : public SimulatorModel { 
public:
    using SimulatorModel::SimulatorModel ;
protected:
    /** \brief Solve for the reference point as the base class does,
     * but tolerate an undefined apparent position (exception or
     * non-finite \f$\xi\f$) by falling back to \f$\nu = \eta\f$
     * with a warning. */
    virtual void updateApparentAbs() ;
    /** \brief Does nothing: ray tracing does not use the Roulette
     * amplitudes; they are computed on demand via ensureAlphaBeta(). */
    virtual void calculateAlphaBeta() ;
    virtual cv::Point2d calculateEta( cv::Point2d ) ;
    /** \brief Distort \a src into \a dst by ray tracing: each
     * pixel is mapped through the lens equation (see the base
     * class contract). */
    virtual void distort(const cv::Mat& src, cv::Mat& dst) ;
    virtual void undistort(const cv::Mat &src, cv::Mat &dst);
    virtual cv::Point2d getDistortedPos(double r, double theta) const ;
private:
};

/* simaux */
/** \brief Draw reference (axis) lines on the image \a img. */
void refLines(cv::Mat& img) ;

/** \brief Exception thrown by methods that have no implementation in
 * the current model or lens hierarchy. */
class NotImplemented : public std::exception
{
public:
    virtual const char * what () ;
};
/** \brief Exception thrown when an operation is not supported for the
 * current configuration. */
class NotSupported : public std::exception
{
public:
    virtual const char * what () ;
};

#endif // COSMOSIM_H
