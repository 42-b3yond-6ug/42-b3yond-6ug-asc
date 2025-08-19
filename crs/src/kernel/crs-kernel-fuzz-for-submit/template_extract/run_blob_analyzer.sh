#!/bin/bash

testfile=$1
fileext=".c"

make clean && make all

if [ -d "./harness/$testfile" ]; then
    for filename in ./harness/$testfile/*$fileext; do
        base=$(basename "$filename" $fileext)
        clang -emit-llvm -fno-discard-value-names -S "$filename" -o "$base.ll" 
        opt -load ./inliner.so -inliner -enable-new-pm=0 "$base.ll" -o "${base}_inlined.ll"
        opt -load ./blob_analyzer.so -blob_analyzer -enable-new-pm=0 "${base}_inlined.ll" 
    done
elif [ -f "./harness/$testfile$fileext" ]; then
    clang -emit-llvm -fno-discard-value-names -S "./harness/$testfile$fileext" -o "$testfile.ll"
    opt -load ./inliner.so -inliner -enable-new-pm=0 "$testfile.ll" -o "${testfile}_inlined.ll"
    opt -load ./blob_analyzer.so -blob_analyzer -enable-new-pm=0 "${testfile}_inlined.ll" 
else
    echo "Error: $testfile is not valid file or directory"
fi
