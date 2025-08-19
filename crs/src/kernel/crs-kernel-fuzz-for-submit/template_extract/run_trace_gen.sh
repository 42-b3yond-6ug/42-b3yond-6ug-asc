#!/bin/bash

crash_handling() {
    if [ $? -ne 124 ]; then
        echo "Error in command: '$BASH_COMMAND'"
        exit 1 
    fi
}

trap 'crash_handling' ERR

name=$1
mkdir -p out && \
bash -c "rm -rf out/*" && \
make inliner >/dev/null 2>&1 && echo "Complete: make inliner" || exit
make trace_generator >/dev/null 2>&1 && echo "Complete: make static analyzer" || exit
clang -emit-llvm -fno-discard-value-names -S "harness/$name.c" -o "out/$name.ll" -O3 >/dev/null 2>&1 && echo "Complete: extract harness IR" || exit
opt -load ./inliner.so -inliner -scalarizer -enable-new-pm=0 "out/$name.ll" -S -o "out/${name}_inlined.ll" >/dev/null 2>&1 && echo "Complete: inline function" || exit
timeout 20m opt -load ./trace_generator.so -trace_generator -enable-new-pm=0 "out/${name}_inlined.ll" >/dev/null
status=$?
if [ $status -eq 0 ]; then
  echo "Complete: harness static analysis"
elif [ $status -eq 124 ]; then
  echo "Timeout: harness static analysis, proceeding to merge"
else
  exit
fi
python3 mergeProtobuf.py >/dev/null && echo "Complete: generating merged.proto" || exit
