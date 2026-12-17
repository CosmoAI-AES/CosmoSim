/**
 * \file cosmosim/PixMapLens.h
 * \brief Lens model read from a sampled potential map.
 * \ingroup simlib_core
 */

#ifndef PIXMAPLENS_H
#define PIXMAPLENS_H

#include "cosmosim/Lens.h"

/**
 * \brief Lens model with a lensing potential loaded from an image file.
 *
 * The potential map is supplied as a cv::Mat (setPsi()) or loaded from
 * an image file (loadPsi()); the derivatives and the Roulette
 * amplitudes are then obtained by numerical differentiation of the
 * sampled potential, as for SampledLens.  The lens equation is solved
 * on the sampled map, so this allows any tabulated potential to be
 * used as a lens, e.g. one exported from an external simulation.
 * The potential map must be centred on the optical axis, with the
 * image axes aligned with the lens-plane \f$x\f$ and \f$y\f$ axes.
 *
 * \see SampledLens for how the derivatives and amplitudes are
 * obtained from the sampled potential.
 */
class PixMapLens : public SampledLens {
public:
    /**
     * \brief Use \a psi as the sampled lensing potential.
     * \param psi the potential map; pixel values are samples of
     * \f$\psi(x,y)\f$ in image (mathematical) coordinates.
     */
    void setPsi( cv::Mat psi ) ;
    /**
     * \brief Load the lensing potential map from the image file
     * \a filename.
     * \param filename path of the image file holding the sampled
     * potential.
     */
    void loadPsi( std::string filename ) ;
} ;
#endif /* PIXMAPLENS_H */
