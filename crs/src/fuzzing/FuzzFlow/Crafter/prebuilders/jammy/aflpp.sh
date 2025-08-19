#!/bin/bash
set -e
set -x

export FUZZER_DIR="/fuzzflow-prebuilt/jammy/fuzzers"

# Use prebuilt LLVM
export PATH="/fuzzflow-prebuilt/jammy/llvm-build/bin:$PATH"
export CC=clang CXX=clang++
ln -s /fuzzflow-prebuilt/jammy/llvm-build/bin/lld /fuzzflow-prebuilt/jammy/llvm-build/bin/ld

# Clone AFL++ and patch
mkdir -p $FUZZER_DIR
git clone "https://github.com/AFLplusplus/AFLplusplus" "${FUZZER_DIR}/aflpp" --branch "v4.10c"
git -C "${FUZZER_DIR}/aflpp" apply "/fuzzer-patches/aflpp.patch"

# Build AFL++
export AFL_NO_X86=1
export PYTHON_INCLUDE=/
make -C "${FUZZER_DIR}/aflpp" -j`nproc` BANDFUZZ=1

rm /fuzzflow-prebuilt/jammy/llvm-build/bin/ld