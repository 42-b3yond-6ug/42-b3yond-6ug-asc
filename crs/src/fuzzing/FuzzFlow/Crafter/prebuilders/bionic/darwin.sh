#!/bin/bash
set -e
set -x

export FUZZER_DIR="/fuzzflow-prebuilt/bionic/fuzzers"

# Use prebuilt LLVM
export PATH="/fuzzflow-prebuilt/bionic/llvm-build/bin:$PATH"
export CC=clang CXX=clang++
ln -s /fuzzflow-prebuilt/bionic/llvm-build/bin/lld /fuzzflow-prebuilt/bionic/llvm-build/bin/ld

# Clone Darwin and patch
mkdir -p $FUZZER_DIR
git clone "https://github.com/TUDA-SSL/DARWIN" "${FUZZER_DIR}/darwin" --branch "main"
git -C "${FUZZER_DIR}/darwin" apply "/fuzzer-patches/darwin.patch"

# Build Darwin
export AFL_NO_X86=1
make -C "${FUZZER_DIR}/darwin" -j`nproc`

# Build AFL runtime
cp /fuzzer-patches/afl-llvm-rt.o.c $FUZZER_DIR/darwin/llvm_mode/afl-llvm-rt.o.c
clang -fPIC -Wno-pointer-sign -c $FUZZER_DIR/darwin/llvm_mode/afl-llvm-rt.o.c -I{$FUZZER_DIR}/darwin -o ${FUZZER_DIR}/afl-llvm-rt.o

rm /fuzzflow-prebuilt/bionic/llvm-build/bin/ld