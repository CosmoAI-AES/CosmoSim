#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net> 

sh Setup/buildvenv.sh
. .venv/build/bin/activate

rm -rf build

conan install . --output-folder=build --build=missing 


( cd build && \
  cmake .. -DCMAKE_TOOLCHAIN_FILE=build/Release/generators/conan_toolchain.cmake -DCMAKE_BUILD_TYPE=Release && \
  cmake --build . && \
  cmake --install . --prefix=../src
) 

# python CosmoSimPy/datagen.py
