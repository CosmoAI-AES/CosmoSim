#! /usr/bin/env python3
# (C) 2022-26: Hans Georg Schaathun <georg@schaathun.net> 

"""!
@brief Helper functions for images including post-processing and
viewing.

The viewing functions are adapted primarily for use in Jupyter
Notebook and may or may not work in other use cases.  Image
coordinates follow the mathematical convention with the origin at
the centre of the image: the @f$x@f$-axis points right and the
@f$y@f$-axis points up.

@ingroup python_package
"""

import numpy as np
import cv2
import argparse
import matplotlib.pyplot as plt

def imshow(im,title=None):
    """!
    @brief Show a greyscale image with an optional title.

    This works directly in Jupyter Lab.

    @param im the image as a numpy array
    @param title optional plot title
    """
    plt.imshow(im,cmap="grey", vmin=0, vmax=255)
    if title is not None:
        plt.title( title )
    plt.axis( "off" )

def showImages(ims,size=(1,3),titles=None):
    """!
    @brief Show several images as subfigures.

    @param ims list of images as numpy arrays
    @param size the number of subfigures as (rows, columns)
    @param titles optional list of one title per image
    """
    (x,y) = size
    fig = plt.figure(figsize=(5*y, 5*x))
    fig.tight_layout(pad=0.0)
    if titles is None:
        titles = [ None for _ in ims ]
    for (i,(im,t)) in enumerate(zip(ims,titles)):
        fig.add_subplot(x, y, i+1)
        imshow(im,t)

def imageCompare(im1,im2,title1=None,title2=None,axiscross=False):
    """!
    @brief Plot two images plus their difference image.

    @param im1 the first image
    @param im2 the second image
    @param title1 optional title for the first image
    @param title2 optional title for the second image
    @param axiscross if true, an axis cross marking the centre of the
    image is added to the two original images, but not to the
    difference image
    @return the matplotlib figure showing the images side by side
    @throws RuntimeError if the images have incompatible sizes
    """
    if im1.shape[:2] != im2.shape[:2]:
        raise RuntimeError( "[imageCompare] Different size images" )
    elif len(im1.shape) > len(im2.shape):
        im2 = cv2.cvtColor(im2,cv2.COLOR_GRAY2RGB)
    elif len(im1.shape) < len(im2.shape):
        im2 = cv2.cvtColor(im2,cv2.COLOR_GRAY2RGB)
    elif im1.shape != im2.shape:
        raise RuntimeError( "[imageCompare] Incompatible image size:"
                           + f"{im1.shape} and {im2.shape}" )

    diff = imageDiff(im1,im2)
    if axiscross:
        im1 = im1.copy()
        im2 = im2.copy()
        drawAxes( im1 )
        drawAxes( im2 )
    return showImages( [ im1, diff, im2 ]
               , size=(1,3)
               , titles=[ title1, "Difference", title2 ] )

def imageCoordinate( pt, im ):
    """!
    @brief Translate a Cartesian point to image co-ordinates in the
    given image.

    Only the size of the image is relevant.  The origin is the centre
    of the image.

    @param pt the point in Cartesian image (mathematical) coordinates
    @param im the image; only its size is used
    @return the point as (column, row) pixel indices, as expected by
    the OpenCV Python drawing functions (e.g. cv2.circle).  Note
    that the C++ imageCoordinate() in simaux returns the (row, col)
    pair in the opposite order.
    """
    nrows, ncols = im.shape[:2]
    (x,y) = pt
    return (  round(x + ncols/2), round(nrows/2 - y) )

def annotateCircle(im,pt,radius,colour=(0,0,255),verbose=0):
    """!
    @brief Draw a circle marking a point on an image.

    This is crude and should be extended with different shapes as
    well as text.

    @param im the image (converted to BGR if greyscale)
    @param pt the centre of the circle, in Cartesian image
    coordinates
    @param radius the radius of the circle
    @param colour the colour of the circle
    @param verbose print the annotation position if verbose > 1
    @return the annotated image
    """
    if len(im.shape) == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    pt = imageCoordinate( pt, im )
    if verbose > 1:
        print( "Annotation at", pt, "colour", colour )
    im = cv2.circle(im,center=pt,radius=round(radius),color=colour, thickness=1)
    return im
def annotatePoint(im,pt,colour=(0,0,255),verbose=0):
    """!
    @brief Mark a point on an image.

    This is crude and should be extended with different shapes as
    well as text.

    @param im the image (converted to BGR if greyscale)
    @param pt the point to mark, in Cartesian image coordinates
    @param colour the colour of the marker
    @param verbose print the annotation position if verbose > 1
    @return the annotated image
    """
    if len(im.shape) == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    r = 4
    pt = imageCoordinate( pt, im )
    if verbose > 1:
        print( "Annotation at", pt, "colour", colour )
    im = cv2.circle(im,center=pt,radius=r,color=colour, thickness=1)
    im = cv2.circle(im,center=pt,radius=1,color=colour, thickness=-1)
    return im

def centreImage(im):
  """!
  @brief Shift an image so that the centre of luminence is the centre
  of the image.

  Input is the image `im` as a numpy array.

  The return value `(centred,(x,y))` consists of the new, shifted
  image `centred` and the co-ordinates `(x,y)` of the centre of
  luminence in the original image, written as normal planar
  co-ordinates where the x-axis points right and the y-axis points
  up.

  @param im the image as a numpy array
  @return a tuple of the centred image and the original centre of
  luminence as (x, y) planar coordinates
  """

  if len(im.shape) > 2:
     grey = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
  else:
      grey = im
  grey = grey.astype(np.float64)
  m,n = grey.shape
  s = grey.sum()

  if s == 0: 
      centred = im
      pt = (0,0)
  else:
      xcol = np.array(range(m))[:,np.newaxis]
      yrow = np.array(range(n))[np.newaxis,:]
      xs = xcol*grey
      ys = yrow*grey
      xm = xs.sum()/s - m/2
      ym = ys.sum()/s - n/2
      pt = (ym,-xm)
      centred = translateImage(im,pt)

  return (centred,pt)

def translateImage(im,pt):
    """!
    @brief Translate the image so that `pt` becomes the new centre.

    The point `pt` is given as Cartesian coordinates relative to the
    centre of the image.

    @param im the image as a numpy array
    @param pt the translation vector as Cartesian coordinates
    @return the translated image
    """
    (ym,xm) = pt
    R = np.float32( [ [ 1, 0, -ym ], [ 0, 1, xm ] ] )
    if len(im.shape) > 2:
        m,n,_ = im.shape
    else:
        m,n = im.shape
    try:
        ret = cv2.warpAffine(im,R,(n,m))
    except Exception as e:
        print( "Error in warpAffine.  Image", im )
        print( "Image shape", (m,n) )
        raise e
    return ret

def crop(im,cropsize=256,verbose=1):
    """!
    @brief Crop the image to size cropsize x cropsize, keeping the
    centre of the image.

    If cropsize is not smaller than the image, the image is returned
    unchanged.

    @param im the image as a numpy array; it must be square
    @param cropsize the size of the cropped image
    @param verbose print the crop size if verbose
    @return the cropped image
    """
    if verbose: print( f"[crop] cropsize={cropsize}" )
    (m,n) = im.shape[:2]
    if cropsize < min(m,n):
        assert m == n
        c = (m-cropsize)/2
        c1 = int(np.floor(c))
        c2 = int(np.ceil(c))
        if len(im.shape) == 2:
            im = im[c1:-c2,c1:-c2]
        else:
            im = im[c1:-c2,c1:-c2,:]
        assert cropsize == im.shape[0]
        assert cropsize == im.shape[1]
    return im

def drawAxes(im):
    """!
    @brief Draw an axis cross on the `im` marking the centre of the
    image.

    @param im the image as a numpy array
    @return the annotated image
    @throws Exception if the image has zero height or width
    """
    m,n = im.shape[:2]
    if m == 0:
        raise Exception( "Image has zero height." )
    if n == 0:
        raise Exception( "Image has zero width." )
    im[int(round(m/2)),:] = 127
    im[:,(round(n/2))] = 127
    return im

def overlay(im1,im2,alpha=1,beta=1,gamma=0):
    """!
    @brief Overlay two images with the given weights.

    Greyscale images are converted to RGB when mixed with colour
    images.

    @param im1 the first (base) image
    @param im2 the second image
    @param alpha weight of the first image
    @param beta weight of the second image
    @param gamma constant added to each pixel
    @return the weighted sum of the images
    """
    d1 = im1.shape
    d2 = im2.shape
    if len(d1) != len(d2):
        if len(d1) == 2:
            im1 = cv2.cvtColor( im1, cv2.COLOR_GRAY2RGB )
        if len(d2) == 2:
            im2 = cv2.cvtColor( im2, cv2.COLOR_GRAY2RGB )
    return cv2.addWeighted(im1, alpha, im2, beta, gamma)

def imageDiff(im1,im2):
    """!
    @brief Return the difference image of im1 and im2, scaling pixel
    values so that zero difference becomes uniform greyscale.

    @param im1 the first image
    @param im2 the second image
    @return the difference image as an 8-bit array
    """
    return ( (im1.astype(float) - im2.astype(float) + 256)/2 ).astype(np.uint8)


if __name__ == "__main__":
    parser = argparse.ArgumentParser( prog = 'Test Image Centring')
    parser.add_argument('-i', '--infile', default="test.png", help="Input file")
    parser.add_argument('-o', '--outfile', default="test-centre.png", help="Output file for centred file.")
    parser.add_argument('-R', '--withaxes', default="test-axes.png", help="Output file with axes")
    args = parser.parse_args()
    im = cv2.imread( args.infile )
    im1 = centreImage(im)[0]
    drawAxes(im)
    drawAxes(im1)
    cv2.imwrite( args.outfile, im1 )
    cv2.imwrite( args.withaxes, im )

