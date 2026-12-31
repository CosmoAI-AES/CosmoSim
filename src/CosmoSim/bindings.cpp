/* (C) 2026: Hans Georg Schaathun <georg@schaathun.net> */

/**
 * \file CosmoSim/bindings.cpp
 * \brief pybind11 bindings exposing the C++ core to Python as the
 * `CosmoSimPy` module.
 * \ingroup pybindings
 *
 * The module exposes the class hierarchies of the C++ core
 * (simlib_core):
 *
 * - the lens models: Lens, SampledLens, SampledPsiFunctionLens,
 *   PsiFunctionLens, SIS, SIE, PointMass, ClusterLens, and the
 *   Amplitudes class holding the Roulette amplitudes loaded from
 *   file;
 * - the light sources: Source, SphericalSource, EllipsoidSource,
 *   SourceConstellation, TriangleSource, and ImageSource;
 * - the simulation models: SimulatorModel, RouletteModel,
 *   RouletteRegenerator, and RaytraceModel;
 * - the model selection enumerations SourceSpec, PsiSpec, ModelSpec,
 *   and LightProfileSpec, mirroring the C++ enums declared here.
 *
 * Images are passed between C++ and Python as cv::Mat objects,
 * exposed through the buffer protocol as `Image`; wrap them as
 * `np.array(im, copy=False)` to obtain a numpy view.  Plane points
 * are exposed as `Point` (cv::Point2d) buffers of two doubles.
 *
 * The Python docstrings given in the pybind11 registrations below
 * are visible through `help()` in Python; the underlying C++ methods
 * are documented in the headers (cosmosim/Lens.h, cosmosim/Source.h,
 * cosmosim/Simulator.h, cosmosim/Roulette.h).
 */

#include "cosmosim/Roulette.h"
#include "cosmosim/Simulator.h"
#include "cosmosim/Source.h"
#include "cosmosim/Lens.h"

#include <opencv2/opencv.hpp>

#include <pybind11/pybind11.h>

#ifndef DEBUG
#define DEBUG debug
#endif

/** \brief Source model specification used by the Python bindings. */
enum SourceSpec { CSIM_SOURCE_SPHERE,   /**< SphericalSource */
                  CSIM_SOURCE_ELLIPSE,  /**< EllipsoidSource */
                  CSIM_SOURCE_IMAGE,    /**< ImageSource */
                  CSIM_SOURCE_TRIANGLE, /**< TriangleSource */
                  CSIM_SOURCE_EXTERN } ; /**< External/user-supplied source */
/** \brief Simulation model specification used by the Python bindings. */
enum ModelSpec { CSIM_MODEL_RAYTRACE,      /**< RaytraceModel */
                  CSIM_MODEL_ROULETTE,    /**< RouletteModel */
                  CSIM_MODEL_ROULETTE_REGEN, /**< RouletteRegenerator */
                  CSIM_NOMODEL } ;        /**< No model selected */
/** \brief Lens model specification used by the Python bindings.
 * Python-facing mirror of this enum: `CosmoSimPy.PsiSpec`. */
enum PsiSpec    { CSIM_PSI_SIS,      /**< Singular isothermal sphere (SIS) */
                  CSIM_PSI_SIE,     /**< Singular isothermal ellipsoid (SIE) */
                  CSIM_PSI_CLUSTER, /**< ClusterLens */
                  CSIM_PSI_PM,      /**< PointMass */
                  CSIM_NOPSI } ;    /**< No lens model */
namespace py = pybind11;

PYBIND11_MODULE(CosmoSimPy, m) {
    m.doc() = "Wrapper for the CosmoSim simulator.\n\n"
        "Exposes the lens models (SIS, SIE, PointMass, ClusterLens, ...),\n"
        "the light sources (SphericalSource, EllipsoidSource, ...), and the\n"
        "simulation models (RaytraceModel, RouletteModel, RouletteRegenerator)\n"
        "of the C++ core library.\n\n"
        "Images are returned as Image (cv::Mat) buffer objects; use\n"
        "np.array(im, copy=False) to view them as numpy arrays.\n"
        "See the CosmoSim documentation for details." ;

    m.def("getDebug", []() { return debug ; },
          "Get the global debug level (0 disables debug output).");
    m.def("setDebug", [](int val) { 
	  if (DEBUG) std::cout << "[setDebug] " << val << std::endl ;
	  debug  = val; },
          "Set the global debug level (0 disables debug output).");

    py::class_<Source>(m, "Source",
            "Base class for the light sources.\n\n"
            "Constructor: (size) draws into a size x size image; "
            "the default size is 512.")
        .def(py::init<int>())
        .def("getImage", &Source::getImage,
             "Draw (if needed) and return the source image.")
        ;
    py::class_<SphericalSource,Source>(m, "SphericalSource",
            "Circularally symmetric source with a Gaussian or Sersic "
            "light profile.\n\n"
            "Constructor: (size, sigma, n_sersic, luminosity, lightprofile).")
        .def(py::init<int,double,double,double,LightProfileSpec>())
        ;
    py::class_<EllipsoidSource,Source>(m, "EllipsoidSource",
            "Elliptical source with a Gaussian or Sersic light profile.\n\n"
            "Constructor: (size, sigma1, sigma2, theta, lightprofile) "
            "or (..., luminosity, n_sersic).")
        .def(py::init<int,double,double,double,LightProfileSpec>())
        .def(py::init<int,double,double,double,LightProfileSpec,double,double>())
        ;
    py::class_<SourceConstellation,Source>(m, "SourceConstellation",
            "Composite source superposing up to 50 member sources.\n\n"
            "Constructor: (size); members are added with "
            "addSource(source, xshift, yshift).")
        .def(py::init<int>())
        .def("addSource", &SourceConstellation::addSource,
             py::keep_alive<1, 2>(),
             "Add a member source at the given offset from the centre.\n\n"
             "The member is kept alive as long as the constellation.")
        ;
    py::class_<TriangleSource,Source>(m, "TriangleSource",
            "Triangular source, mainly for debugging and testing.\n\n"
            "Constructor: (size, sigma, theta).")
        .def(py::init<int,double,double>())
        ;
    py::class_<ImageSource,Source>(m, "ImageSource",
            "Source using an arbitrary image file.\n\n"
            "Constructor: (size, filename).")
        .def(py::init<int,std::string>())
        ;
    py::class_<Lens>(m, "Lens",
            "Abstract base class for gravitational lens models.\n\n"
            "The lens is described by its lensing potential psi and, "
            "for the Roulettes framework, by the Roulette amplitudes "
            "alpha(m,s) and beta(m,s).")
        .def(py::init<>())
        .def("calculateAlphaBeta", &Lens::calculateAlphaBeta,
             "Calculate and cache Roulette amplitudes up to the given order "
             "for the given lens-plane point.")
        .def("getAlphaXi", &Lens::getAlphaXi,
             "Get the cached amplitude alpha(m,s) from the most recent "
             "calculateAlphaBeta() call.")
        .def("getBetaXi", &Lens::getBetaXi,
             "Get the cached amplitude beta(m,s) from the most recent "
             "calculateAlphaBeta() call.")
        .def("getXi", &Lens::getXi,
             "Solve the lens equation for the given source-plane position.")
        .def("psiValue", &Lens::psiValue,
             "Evaluate the lensing potential psi(x, y).")
        .def("psiXvalue", &Lens::psiXvalue,
             "Evaluate d(psi)/dx, the x-component of the deflection.")
        .def("psiYvalue", &Lens::psiYvalue,
             "Evaluate d(psi)/dy, the y-component of the deflection.")
        .def("psiXXvalue", &Lens::psiXXvalue,
             "Evaluate d2(psi)/dx2.")
        .def("psiXYvalue", &Lens::psiXYvalue,
             "Evaluate d2(psi)/dxdy.")
        .def("psiYYvalue", &Lens::psiYYvalue,
             "Evaluate d2(psi)/dy2.")
        .def("psiSampleStep", &Lens::psiSampleStep,
             "The grid step of the sampled potential map (one "
             "lens-plane unit at the standard resolutions), or "
             "zero for analytic lenses.")
        .def("psiSampleExtent", &Lens::psiSampleExtent,
             "The extent of the sampled potential map - the largest "
             "distance from the centre at which the sampled lenses "
             "can be evaluated, with the margin of one pixel for "
             "the rounding - or zero for analytic lenses.")
        .def("detA", &Lens::detA,
             "Evaluate the determinant of the amplification matrix "
             "det A(x, y); the critical curve is its zero contour.")
        .def("criticalXi", &Lens::criticalXi,
             "Radius of the critical curve in the given direction "
             "(radians); the innermost crossing, or a RuntimeError "
             "if the ray does not cross the critical curve.")
        .def("criticalCurves",
             [](const Lens &lens, double extent, int resolution) {
                py::list res ;
                for (auto &curve : lens.criticalCurves(extent, resolution)) {
                   py::list c ;
                   for (auto &p : curve)
                      c.append(py::make_tuple(p.x, p.y)) ;
                   res.append(c) ;
                }
                return res ;
             },
             py::arg("extent"), py::arg("resolution"),
             "The complete critical curve(s) as lists of (x, y) "
             "polygons, extracted as zero contours of det A on a "
             "grid covering [-extent, extent]^2.  A RuntimeError "
             "is raised when no curve is found: for a sampled "
             "lens, no negative-amplification region lies outside "
             "the central cut-out (five sampling steps) within the "
             "sampled extent, so the curve, if any, is unresolvable "
             "at the data's sampling rate (issues #303, #316); for "
             "an analytic lens, no critical curve lies within the "
             "searched domain.")
        .def("causticCurves",
             [](const Lens &lens, double extent, int resolution) {
                py::list res ;
                for (auto &curve : lens.causticCurves(extent, resolution)) {
                   py::list c ;
                   for (auto &p : curve)
                      c.append(py::make_tuple(p.x, p.y)) ;
                   res.append(c) ;
                }
                return res ;
             },
             py::arg("extent"), py::arg("resolution"),
             "The complete caustic curve(s) as lists of (x, y) "
             "polygons: the image of the critical curve(s) under "
             "the lens equation, generic over all lens models.  "
             "A RuntimeError is raised when no critical curve is "
             "found, propagated from criticalCurves() (issues "
             "#303, #316).")
        .def("caustic", &Lens::caustic,
             "Caustic point in the source plane for the given "
             "direction (radians); a RuntimeError if the ray does "
             "not cross the critical curve.")
        .def("getAlphaPy", &Lens::getAlphaPy,
             "Evaluate the Roulette amplitude alpha(m,s) at (x, y).")
        .def("getBetaPy", &Lens::getBetaPy,
             "Evaluate the Roulette amplitude beta(m,s) at (x, y).")
        ;
    py::class_<SampledLens,Lens>(m, "SampledLens",
            "Lens model with a sampled (tabulated) lensing potential.\n\n"
            "Derivatives and Roulette amplitudes are computed by "
            "numerical differentiation of the sampled potential.") ;
    py::class_<SampledPsiFunctionLens,SampledLens,Lens>(m, "SampledPsiFunctionLens",
            "Sampled version of a PsiFunctionLens.\n\n"
            "Wraps the analytical lens and samples its potential on a "
            "grid.\nConstructor: (lens[, size]), default size 512.")
        .def(py::init<PsiFunctionLens *>())
        .def(py::init<PsiFunctionLens *,int>()) ;
    py::class_<PsiFunctionLens,Lens>(m, "PsiFunctionLens",
            "Lens model combining an analytical potential with Roulette "
            "amplitudes loaded from file.\n\n"
            "The geometry is set with setEinsteinR(), setOrientation(), "
            "and setRatio().")
        .def(py::init<>())
        .def("calculateAlphaBeta", &PsiFunctionLens::calculateAlphaBeta,
             "Calculate and cache Roulette amplitudes up to the given order "
             "for the given lens-plane point.")
        .def("getAlphaXi", &PsiFunctionLens::getAlphaXi,
             "Get the cached amplitude alpha(m,s).")
        .def("getBetaXi", &PsiFunctionLens::getBetaXi,
             "Get the cached amplitude beta(m,s).")
        .def("getAlpha", &PsiFunctionLens::getAlpha,
             "Evaluate the Roulette amplitude alpha(m,s) at the given "
             "lens-plane point, using the loaded amplitude file.")
        .def("getBeta", &PsiFunctionLens::getBeta,
             "Evaluate the Roulette amplitude beta(m,s) at the given "
             "lens-plane point, using the loaded amplitude file.")
        .def("setEinsteinR", &PsiFunctionLens::setEinsteinR,
             "Set the Einstein radius.")
        .def("setOrientation", &PsiFunctionLens::setOrientation,
             "Set the orientation angle in degrees.")
        .def("setRatio", &PsiFunctionLens::setRatio,
             "Set the ellipse ratio; must be in the open interval (0,1).")
        .def("setFile", &PsiFunctionLens::setFile,
             "Load Roulette amplitudes from the given file.")
        .def("setAmplitudes", &PsiFunctionLens::setAmplitudes,
             py::keep_alive<1, 2>(),
             "Use the given Amplitudes object (not owned by the lens, but "
             "kept alive as long as the lens lives).")
        .def("getEinsteinR", &PsiFunctionLens::getEinsteinR,
             "Get the Einstein radius.")
        ;
    py::class_<SIS,PsiFunctionLens>(m, "SIS",
            "Singular isothermal sphere lens.\n\n"
            "The potential is proportional to r, giving a constant "
            "deflection everywhere.")
        .def(py::init<>())
        .def("psiValue", &SIS::psiValue,
             "Evaluate the lensing potential psi(x, y) of the SIS.")
        .def("psiXvalue", &SIS::psiXvalue,
             "Evaluate d(psi)/dx for the SIS.")
        .def("psiYvalue", &SIS::psiYvalue,
             "Evaluate d(psi)/dy for the SIS.")
        .def("getXi", &SIS::getXi,
             "Solve the lens equation for the given source-plane position.")
        .def("criticalXi", &SIS::criticalXi,
             "Radius of the critical curve in the given direction.")
        ;
    py::class_<SIE,PsiFunctionLens>(m, "SIE",
            "Singular isothermal ellipsoid lens.\n\n"
            "The elliptical generalisation of the SIS; the ellipse ratio "
            "and orientation are set with setRatio() and setOrientation().")
        .def(py::init<>())
        .def("psiValue", &SIE::psiValue,
             "Evaluate the lensing potential psi(x, y) of the SIE.")
        .def("psiXvalue", &SIE::psiXvalue,
             "Evaluate d(psi)/dx for the SIE.")
        .def("psiYvalue", &SIE::psiYvalue,
             "Evaluate d(psi)/dy for the SIE.")
        .def("getXi", &SIE::getXi,
             "Solve the lens equation for the given source-plane position.")
        .def("criticalXi", &SIE::criticalXi,
             "Radius of the critical curve in the given direction.")
        ;
    py::class_<PointMass,PsiFunctionLens>(m, "PointMass",
            "Point-mass lens.\n\n"
            "The potential is proportional to ln(r) and the lens "
            "equation has a closed-form solution.")
        .def(py::init<>())
        .def("psiValue", &PointMass::psiValue,
             "Evaluate the lensing potential psi(x, y) of the point mass.")
        .def("psiXvalue", &PointMass::psiXvalue,
             "Evaluate d(psi)/dx for the point mass.")
        .def("psiYvalue", &PointMass::psiYvalue,
             "Evaluate d(psi)/dy for the point mass.")
        .def("getXi", &PointMass::getXi,
             "Closed-form solution of the lens equation for the given "
             "source-plane position.")
        ;
    py::class_<ClusterLens,PsiFunctionLens>(m, "ClusterLens",
            "Cluster of several lenses superposed on the lens plane.\n\n"
            "Up to 50 component lenses are added with "
            "addLens(lens, xshift, yshift); the potential is the sum "
            "of the component potentials.")
        .def(py::init<>())
        .def("addLens", &ClusterLens::addLens,
             py::keep_alive<1, 2>(),
             "Add a component lens at the given offset in the lens plane.\n\n"
             "The component is kept alive as long as the cluster.")
        .def("calculateAlphaBeta", &ClusterLens::calculateAlphaBeta,
             "Calculate and cache the cluster Roulette amplitudes, "
             "summing over the components.")
        .def("psiValue", &ClusterLens::psiValue,
             "Evaluate the cluster potential psi(x, y).")
        .def("psiXvalue", &ClusterLens::psiXvalue,
             "Evaluate d(psi)/dx for the cluster.")
        .def("psiYvalue", &ClusterLens::psiYvalue,
             "Evaluate d(psi)/dy for the cluster.")
        ;

    py::class_<Amplitudes>(m, "Amplitudes",
            "Roulette amplitudes alpha and beta loaded from file.\n\n"
            "Constructor: (filename); the file has one m:s:alpha:beta "
            "line per index pair, with SymEngine expressions in the "
            "variables x, y, g, f, and p.  SIE term-table files "
            "(sietables) are also supported and load without "
            "any expression parsing or compilation.")
        .def(py::init<std::string>())
        .def("getMaxOrder", &Amplitudes::getMaxOrder,
             "The highest Roulette order m for which amplitudes were "
             "found in the file (-1 if none).")
        .def("isDefined", &Amplitudes::isDefined,
             "Test whether the amplitude (m, s) is defined in the file.",
             py::arg("m"), py::arg("s"))
        .def("alpha",
             []( Amplitudes &a, double x, double y, int m, int s,
                 double einsteinR, double ellipseratio, double theta ) {
                 return a.alpha( cv::Point2d( x, y ), m, s, einsteinR,
                                 ellipseratio, theta ) ;
             },
             "Evaluate the Roulette amplitude alpha(m, s) at the "
             "lens-plane point (x, y), with the given Einstein radius, "
             "ellipse ratio, and orientation angle in radians.",
             py::arg("x"), py::arg("y"), py::arg("m"), py::arg("s"),
             py::arg("einsteinR"), py::arg("ellipseratio"),
             py::arg("theta"))
        .def("beta",
             []( Amplitudes &a, double x, double y, int m, int s,
                 double einsteinR, double ellipseratio, double theta ) {
                 return a.beta( cv::Point2d( x, y ), m, s, einsteinR,
                                ellipseratio, theta ) ;
             },
             "Evaluate the Roulette amplitude beta(m, s) at the "
             "lens-plane point (x, y), with the given Einstein radius, "
             "ellipse ratio, and orientation angle in radians.",
             py::arg("x"), py::arg("y"), py::arg("m"), py::arg("s"),
             py::arg("einsteinR"), py::arg("ellipseratio"),
             py::arg("theta"))
        ;
    py::class_<SimulatorModel>(m, "SimulatorModel",
            "Base class for the simulation models.\n\n"
            "Combines a Source and a Lens and produces the "
            "gravitationally distorted image.")
        .def(py::init<>())
        .def("update", py::overload_cast<>(&SimulatorModel::update),
             "Recalculate the distorted image from the current state.")
        .def("setSource", &SimulatorModel::setSource,
             py::keep_alive<1, 2>(),
             "Set the light source (kept alive as long as the simulator).")
        .def("setXY", &SimulatorModel::setXY,
             "Set the actual source position using Cartesian coordinates.")
        .def("setPolar", &SimulatorModel::setPolar,
             "Set the actual source position using polar coordinates "
             "(angle in degrees).")
        .def("setNterms", &SimulatorModel::setNterms,
             "Set the highest Roulette order used in the expansion.")
        .def("setMaskMode", &SimulatorModel::setMaskMode,
             "Enable/disable masking outside the mask radius.")
        .def("setBGColour", &SimulatorModel::setBGColour,
             "Set the background greyscale value used outside the mask.")
        .def("setMaskRadius", &SimulatorModel::setMaskRadius,
             "Set the mask radius.")
        .def("getActual", &SimulatorModel::getActual,
             "Get the actual (undistorted) source image.")
        .def("getDistorted", &SimulatorModel::getDistorted,
             "Get the gravitationally distorted (lensed) image.")
        .def("getRelativeEta", &SimulatorModel::getRelativeEtaPy,
             "Get the source position relative to the given lens-plane "
             "point, as a Point.")
        .def("getOffset", &SimulatorModel::getOffset,
             "Get the offset in the source plane resulting from moving "
             "the reference point.")
        .def("getEta", &SimulatorModel::getEta,
             "Get the actual source position in the source plane.")
        .def("getNu", &SimulatorModel::getNu,
             "Get the reference (apparent) position in the source plane.")
        .def("ensureAlphaBeta", &SimulatorModel::ensureAlphaBeta,
             "Make sure the Roulette amplitudes are cached for the "
             "current reference point, computing them at xi if needed.\n\n"
             "RaytraceModel computes the amplitudes only on demand "
             "through this method; after update() on a RouletteModel "
             "they are already cached and it is a no-op.")
        .def("getCritical", &SimulatorModel::getCritical,
             "Get an image highlighting the critical curve of the lens.")
        .def("getCaustics", &SimulatorModel::getCaustics,
             "Get an image highlighting the caustics of the lens.")
        .def("drawCritical", &SimulatorModel::drawCritical,
             "Draw the critical curve on the given image.")
        .def("drawCaustics", &SimulatorModel::drawCaustics,
             "Draw the caustics on the given image.")
        .def("setLens", &SimulatorModel::setLens,
             py::keep_alive<1, 2>(),
             "Set the gravitational lens model (kept alive as long as "
             "the simulator).") ;
    py::class_<RouletteModel,SimulatorModel>(m, "RouletteModel",
            "Simulation model using the Roulettes approximation.\n\n"
            "The distorted image is computed from the Roulette "
            "amplitudes of the lens up to the order set with "
            "setNterms().")
        .def(py::init<>())
        .def("setLens", &RouletteModel::setLens,
             py::keep_alive<1, 2>(),
             "Set the lens providing the Roulette amplitudes (kept alive "
             "as long as the simulator).") ;
    py::class_<RouletteRegenerator,RouletteModel>(m, "RouletteRegenerator",
            "Roulette model regenerating an image from externally "
            "given amplitudes.\n\n"
            "The amplitudes are set with setAlphaXi() and setBetaXi(), "
            "and the reference point with setCentrePy().")
        .def(py::init<>())
        .def("setNu", &RouletteRegenerator::setNuPy,
             "Set the reference point nu at (x, y).")
        .def("setCentrePy", &RouletteRegenerator::setCentrePy,
             "Set the centre at (x, y) and the source at the origin.")
        .def("setAlphaXi", &RouletteRegenerator::setAlphaXi,
             "Set the amplitude alpha(m,s) to the given value.")
        .def("setBetaXi", &RouletteRegenerator::setBetaXi,
             "Set the amplitude beta(m,s) to the given value.") ;

    py::class_<RaytraceModel,SimulatorModel>(m, "RaytraceModel",
            "Simulation model based on exact ray tracing.\n\n"
            "Every pixel is traced back through the lens equation, "
            "as opposed to the Roulettes approximation.")
        .def(py::init<>()) ;

    pybind11::enum_<PsiSpec>(m, "PsiSpec",
            "Lens model selection: SIE, SIS, Cluster, PM, NoPsi.")
       .value( "SIE", CSIM_PSI_SIE )
       .value( "SIS", CSIM_PSI_SIS )
       .value( "Cluster", CSIM_PSI_CLUSTER )
       .value( "PM", CSIM_PSI_PM )
       .value( "NoPsi", CSIM_NOPSI ) ;
    pybind11::enum_<SourceSpec>(m, "SourceSpec",
            "Source model selection: Sphere, Ellipse, Image, Triangle.")
       .value( "Sphere", CSIM_SOURCE_SPHERE )
       .value( "Ellipse", CSIM_SOURCE_ELLIPSE )
       .value( "Image", CSIM_SOURCE_IMAGE )
       .value( "Triangle", CSIM_SOURCE_TRIANGLE ) ;
    pybind11::enum_<ModelSpec>(m, "ModelSpec",
            "Simulation model selection: Raytrace, Roulette, "
            "RouletteRegenerator, NoModel.")
       .value( "Raytrace", CSIM_MODEL_RAYTRACE )
       .value( "Roulette", CSIM_MODEL_ROULETTE  )
       .value( "RouletteRegenerator", CSIM_MODEL_ROULETTE_REGEN  )
       .value( "NoModel", CSIM_NOMODEL  )  ;
    pybind11::enum_<LightProfileSpec>(m, "LightProfileSpec",
            "Light profile selection: Gaussian or Sersic.")
       .value( "Gaussian", CSIM_LIGHT_GAUSSIAN )
       .value( "Sersic", CSIM_LIGHT_SERSIC );

    // cv::Mat binding from https://alexsm.com/pybind11-buffer-protocol-opencv-to-numpy/
    pybind11::class_<cv::Mat>(m, "Image", pybind11::buffer_protocol(),
            "OpenCV image (cv::Mat) exposed as a numpy-compatible buffer.\n\n"
            "Wrap with np.array(im, copy=False) to view the image as a "
            "numpy array.")
        .def_buffer([](cv::Mat& im) -> pybind11::buffer_info {
              int t = im.type() ;
              if ( (t&CV_64F) == CV_64F ) {
                if (DEBUG) std::cout << "[CosmoSimPy] CV_64F\n" ;
                return pybind11::buffer_info(
                    // Pointer to buffer
                    im.data,
                    // Size of one scalar
                    sizeof(double),
                    // Python struct-style format descriptor
                    pybind11::format_descriptor<double>::format(),
                    // Number of dimensions
                    3,
                        // Buffer dimensions
                    { im.rows, im.cols, im.channels() },
                    // Strides (in bytes) for each index
                    {
                        sizeof(double) * im.channels() * im.cols,
                        sizeof(double) * im.channels(),
                        sizeof(unsigned char)
                    }
                    );
              } else { // default is 8bit integer
                return pybind11::buffer_info(
                    // Pointer to buffer
                    im.data,
                    // Size of one scalar
                    sizeof(unsigned char),
                    // Python struct-style format descriptor
                    pybind11::format_descriptor<unsigned char>::format(),
                    // Number of dimensions
                    3,
                        // Buffer dimensions
                    { im.rows, im.cols, im.channels() },
                    // Strides (in bytes) for each index
                    {
                        sizeof(unsigned char) * im.channels() * im.cols,
                        sizeof(unsigned char) * im.channels(),
                        sizeof(unsigned char)
                    }
                 );
              } ;
        });
    // Note.  The cv::Mat object returned needs to by wrapped in python:
    // `np.array(im, copy=False)` where `im` is the `Mat` object.

    pybind11::class_<cv::Point2d>(m, "Point", pybind11::buffer_protocol(),
            "Point in the plane (cv::Point2d), exposed as a buffer of "
            "two doubles.\n\nWrap with np.array(pt) to get the (x, y) "
            "coordinates.")
        .def(py::init<>())
        .def_buffer([](cv::Point2d& pt) -> pybind11::buffer_info {
                return pybind11::buffer_info(
                    // Pointer to buffer
                    & pt,
                    // Size of one scalar
                    sizeof(double),
                    // Python struct-style format descriptor
                    pybind11::format_descriptor<double>::format(),
                    // Number of dimensions
                    1,
                        // Buffer dimensions
                    { 2 },
                    // Strides (in bytes) for each index
                    {
                        sizeof(double)
                    }
                 );
        });

}
