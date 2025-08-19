#!/bin/bash

set -e
set -x

export PATH="/fuzzflow-prebuilt/bionic/llvm-build/bin:$PATH"
export LIB_FUZZING_ENGINE=-fsanitize=fuzzer
export AFL_MAP_SIZE=2621440
export AFL_LLVM_DICT2FILE=$OUT/bandfuzz.dict
export AFL_LLVM_DICT2FILE_NO_MAIN=1
export AFL_USE_ASAN=1

export CC=/fuzzflow-prebuilt/bionic/fuzzers/aflpp/afl-clang-fast
export CXX=/fuzzflow-prebuilt/bionic/fuzzers/aflpp/afl-clang-fast++

exec $ORIG_ENTRY $@