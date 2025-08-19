#!/bin/bash
set -e
set -x

export FUZZER_DIR="/fuzzflow-prebuilt/bionic/fuzzers"

# Use prebuilt LLVM
export PATH="/fuzzflow-prebuilt/bionic/llvm-build/bin:$PATH"
export CC=clang CXX=clang++
ln -s /fuzzflow-prebuilt/bionic/llvm-build/bin/lld /fuzzflow-prebuilt/bionic/llvm-build/bin/ld

# Build BandFuzz driver
clang++ -std=c++11 -O3 -c /fuzzer-patches/bandfuzz-driver.cpp -o $FUZZER_DIR/bandfuzz-driver.o
clang++ -std=c++11 -O3 -stdlib=libc++ -c /fuzzer-patches/bandfuzz-driver.cpp -o $FUZZER_DIR/bandfuzz-driver-libc++.o

# Build BandFuzz runtime
clang -g -O3 -c -w -fPIC /fuzzer-patches/bandfuzz-rt.c -o ${FUZZER_DIR}/bandfuzz-rt.o

# Build LLVM Pass
LLVM_CXXFLAGS="`llvm-config --cxxflags` -fno-exceptions -Wno-deprecated-declarations"
clang++ -fno-rtti -O3 -g $LLVM_CXXFLAGS /fuzzer-patches/SanCovPass.cpp -fPIC -shared -Wl,-soname,ArgFuzzPass.so -o $FUZZER_DIR/SanCovPass.so

rm /fuzzflow-prebuilt/bionic/llvm-build/bin/ld