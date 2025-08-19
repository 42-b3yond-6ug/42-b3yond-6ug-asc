#!/bin/bash
set -e
set -x

export FUZZER_DIR="/fuzzflow-prebuilt/bionic/fuzzers"

# Use prebuilt LLVM
export PATH="/fuzzflow-prebuilt/bionic/llvm-build/bin:$PATH"
export CC=clang CXX=clang++
ln -s /fuzzflow-prebuilt/bionic/llvm-build/bin/lld /fuzzflow-prebuilt/bionic/llvm-build/bin/ld

# Clone HonggFuzz and patch
mkdir -p $FUZZER_DIR
git clone "https://github.com/google/honggfuzz" "${FUZZER_DIR}/honggfuzz" --branch "oss-fuzz"
git -C "${FUZZER_DIR}/honggfuzz" apply "$SOURCE_DIR//fuzzer-patches/honggfuzz.patch"

# Build HonggFuzz
export AFL_NO_X86=1
export PYTHON_INCLUDE=/
make -C "${FUZZER_DIR}/honggfuzz" -j`nproc` BANDFUZZ=1

rm /fuzzflow-prebuilt/bionic/llvm-build/bin/ld