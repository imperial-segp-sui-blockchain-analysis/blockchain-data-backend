#!/bin/bash

# Navigate to the build directory and exit if this fails
cd "$(dirname "$0")/build" || exit 1

# Clean previous builds
rm -rf *

# Run CMake and make
cmake ..
make

# Find the .so file (assuming it's named libanalysis_cpp.so)
SO_FILE=$(find . -name "libanalysis_cpp*.so")

if [ -z "$SO_FILE" ]; then
    echo "Error: Compiled .so file not found!"
    exit 1
fi

# Move and rename the .so file to src/
mv "$SO_FILE" ../../src/analysis_cpp.so

echo "Build successful. Moved analysis_cpp.so to src/"