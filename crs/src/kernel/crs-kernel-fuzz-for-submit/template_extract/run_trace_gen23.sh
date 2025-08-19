#!/bin/bash

name=$1
mkdir -p out && \
bash -c "rm -rf out/*" && \
make trace_generator && \
clang -emit-llvm -fno-discard-value-names -S "../linux_kernel_harnesses/$name/harness_L2.c" -o "$name.ll" -O3 && \
opt -load ./inliner.so -inliner -scalarizer -enable-new-pm=0 "$name.ll" -S -o "${name}_inlined.ll" && \
opt -load ./trace_generator.so -trace_generator -enable-new-pm=0 "${name}_inlined.ll"
