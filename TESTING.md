# Testing

## Testing tools

+ compareimages.sh
+ compare.py - compare images
+ config.sh - configuration helper
+ env.sh - runtime environment
+ makeimages.sh
+ maskedcompare.py - compare images restricted to circular mask
+ montageimages.sh - make a montage of images compared and their diff
+ montage.sh - make a montage of images compared and their diff

## Test suits

There are three sets of tests included with the source.

- Validation directory.  Validation tests check internal consistency, 
  usually by comparing two different simulation modes against each other.
- RegressionTest directory.  The regression test compare output to stored
  output from previous versions and check for changes.
- Test directory with exploratory tests which require manual validation.  

