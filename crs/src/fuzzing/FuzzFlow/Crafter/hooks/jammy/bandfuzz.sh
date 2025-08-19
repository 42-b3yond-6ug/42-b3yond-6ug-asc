#!/bin/bash

set -e
set -x

export PATH="/fuzzflow-prebuilt/jammy/llvm-build/bin:$PATH"
export LIB_FUZZING_ENGINE=-fsanitize=fuzzer
export AFL_USE_ASAN=1
export BANDFUZZ_COMPILETIME=1
export BANDFUZZ_RUNTIME=/fuzzflow-prebuilt/jammy/fuzzers/bandfuzz-rt.o

export CC=/fuzzflow-prebuilt/argus
export CXX=/fuzzflow-prebuilt/argus++

cp /fuzzflow-prebuilt/argus /fuzzflow-prebuilt/argus++
cp /fuzzflow-prebuilt/jammy/fuzzers/SanCovPass.so /SanCovPass.so
cp /fuzzflow-prebuilt/jammy/fuzzers/bandfuzz-driver.o /bandfuzz-driver.o
cp /fuzzflow-prebuilt/jammy/fuzzers/bandfuzz-driver-libc++.o /bandfuzz-driver-libc++.o
exec $ORIG_ENTRY $@