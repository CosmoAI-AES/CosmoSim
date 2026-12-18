#ifndef ROULETTE_H
#define ROULETTE_H

#include "Simulator.h"
#include "Lens.h"

#include <symengine/expression.h>
#include <symengine/lambda_double.h>

using namespace SymEngine;

#define PI 3.14159265358979323846

/**
 * \file cosmosim/Roulette.h
 * \brief Simulation models based on the Roulettes framework.
 * \ingroup simlib_core
 *
 * The Roulettes framework (Chris Clarkson) expands the gravitational
 * distortion of the image in Roulettes polynomials, with coefficients
 * (amplitudes) \f$\alpha_{m,s}\f$ and \f$\beta_{m,s}\f$ determined by
 * the lens.  RouletteModel simulates the lensed image from these
 * amplitudes; RouletteRegenerator regenerates an image from amplitudes
 * given explicitly rather than calculated from a lens.
 */


/**
 * \brief Simulation model using the Roulettes approximation.
 *
 * The distorted image is computed from the Roulette amplitudes
 * \f$\alpha_{m,s}\f$ and \f$\beta_{m,s}\f$ of the lens, evaluated at
 * the reference point, using the Roulettes expansion up to the order
 * set with setNterms().  When a lens is set with setLens(), the
 * amplitudes are taken from the lens; otherwise the amplitudes stored
 * in the model itself are used.
 */
class RouletteModel : public SimulatorModel { 
public:
    RouletteModel();

    using SimulatorModel::SimulatorModel ;
    /** \brief Set the lens providing the Roulette amplitudes. */
    virtual void setLens( Lens* lens ) ;
    // void setCentre( cv::Point2d ) ;
protected:
    /** \brief The roulette amplitudes, zero-initialised.  Only orders
     * set with setAlphaXi() take non-zero values. */
    std::array<std::array<double, 202>, 201> alphas_val {};
    /** \brief The roulette amplitudes, zero-initialised.  Only orders
     * set with setBetaXi() take non-zero values. */
    std::array<std::array<double, 202>, 201> betas_val {};

    /**
     * \brief The source-plane position observed at the polar
     * coordinates (\a r, \a theta) relative to the reference point,
     * computed from the Roulettes expansion.
     */
    virtual cv::Point2d getDistortedPos(double r, double theta) const;
};


/**
 * \brief Roulette model regenerating an image from externally given
 * amplitudes.
 *
 * Instead of calculating the amplitudes from a lens potential, the
 * Roulette amplitudes are set directly with setAlphaXi() and
 * setBetaXi(), and the image is regenerated around a centre given with
 * setCentre().  This is used to test the Roulettes framework itself,
 * and to regenerate images from stored amplitude tables.
 */
class RouletteRegenerator : public RouletteModel { 
  public:
    using RouletteModel::RouletteModel ;
    /**
     * \brief Set the centre \a pt (used as the reference point) and
     * the actual source position \a eta.
     */
    void setCentre( cv::Point2d pt, cv::Point2d eta ) ;
    /**
     * \brief Python-friendly wrapper for setCentre(), with the centre
     * at (\a x, \a y) and the source at the origin.
     */
    void setCentrePy( double x, double y ) ;
    /**
     * \brief Set the amplitude \f$\alpha_{m,s}\f$ to the value \a val.
     */
    void setAlphaXi( int m, int s, double val ) ;
    /**
     * \brief Set the amplitude \f$\beta_{m,s}\f$ to the value \a val.
     */
    void setBetaXi( int m, int s, double val ) ;
    /**
     * \brief Python-friendly wrapper to set the reference point
     * \f$\nu\f$ at (\a x, \a y).
     */
    void setNuPy( double x, double y) ;
  protected:
    /** \brief Does nothing: the reference position is set explicitly
     * with setCentre() instead of being derived from the lens. */
    virtual void updateApparentAbs() ;
  private:
};


#endif /* ROULETTE_H */
