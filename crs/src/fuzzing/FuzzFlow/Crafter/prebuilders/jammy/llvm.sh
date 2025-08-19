#!/bin/bash
set -e
set -x

git clone --depth 1 --branch release/16.x https://github.com/llvm/llvm-project /workspaces/llvm-project

mkdir -p /fuzzflow-prebuilt/jammy/llvm-build
cd /workspaces/llvm-project
mkdir build
cd build
cmake -DLLVM_ENABLE_PROJECTS="clang;clang-tools-extra;lld" -DLLVM_ENABLE_RUNTIMES="compiler-rt;libcxx;libcxxabi" -DLIBCXX_ENABLE_SHARED=OFF -DLIBCXX_ENABLE_STATIC_ABI_LIBRARY=ON -DLIBCXXABI_ENABLE_SHARED=OFF -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/fuzzflow-prebuilt/jammy/llvm-build -G "Ninja" ../llvm
cmake --build . --target install