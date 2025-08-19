#!/bin/bash

choice=$1
testfile=$2
fileext=".c"

make clean && make $choice

if [ -d "./harness/$testfile" ]; then
    for filename in ./harness/$testfile/*$fileext; do
        base=$(basename "$filename" $fileext)
        clang -emit-llvm -fno-discard-value-names -S "$filename" -o "$base.ll" 
        opt -load ./$choice.so -$choice -enable-new-pm=0 "$base.ll" 
        mv syscall_analysis.json "$base.json"
    done
elif [ -f "./harness/$testfile$fileext" ]; then
    clang -emit-llvm -fno-discard-value-names -S "./harness/$testfile$fileext" -o "$testfile.ll"
    opt -load ./$choice.so -$choice -enable-new-pm=0 "$testfile.ll"
    mv syscall_analysis.json "$testfile.json"
else
    echo "Error: $testfile is not valid file or directory"
fi