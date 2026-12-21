#! /bin/sh
# (C) 2026: Hans Georg Schaathun <georg@schaathun.net> 

sh Setup/buildvenv.sh
. .venv/build/bin/activate

rm -rf build

# OpenMP (issue #133): Linux (gcc/libgomp) and Windows (MSVC/vcomp)
# ship the runtime with the compiler; Apple clang has none, so macOS
# takes it from brew and CMake needs a hint to find it.
case $( uname -s ) in
   Darwin) CMAKE_ARGS="-DOpenMP_ROOT=$(brew --prefix libomp)" ;;
   * ) CMAKE_ARGS="" ;;
esac

conan install . --output-folder=build --build=missing 


( cd build && \
  cmake .. -DCMAKE_TOOLCHAIN_FILE=build/Release/generators/conan_toolchain.cmake -DCMAKE_BUILD_TYPE=Release $CMAKE_ARGS && \
  cmake --build . && \
  cmake --install . --prefix=../src
) 

# python CosmoSimPy/datagen.py
