/**
 * \file cosmosim/PixMapLens.h
 * \brief Lens model read from a sampled potential map.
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
 * sampled potential, as for SampledLens.
 */
class PixMapLens : public SampledLens {
public:
    /** \brief Use \a psi as the sampled lensing potential. */
    void setPsi( cv::Mat psi ) ;
    /**
     * \brief Load the lensing potential map from the image file
     * \a filename.
     */
    void loadPsi( std::string filename ) ;
} ;
#endif /* PIXMAPLENS_H */
