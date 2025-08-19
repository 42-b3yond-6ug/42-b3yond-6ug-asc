# Ubuntu 18.04 (Bionic)
# Prebuilder for LLVM-16
wget https://github.com/Kitware/CMake/releases/download/v3.13.4/cmake-3.13.4-Linux-x86_64.tar.gz -O /tmp/cmake.tar.gz
mkdir -p /tmp/cmake
tar zxf /tmp/cmake.tar.gz -C /tmp/cmake
git clone --depth 1 --branch release/16.x https://github.com/llvm/llvm-project /workspaces/llvm-project
mkdir -p /fuzzflow-prebuilt/bionic/llvm-build
cd /workspaces/llvm-project
mkdir build
cd build
/tmp/cmake/cmake-3.13.4-Linux-x86_64/bin/cmake -DLLVM_ENABLE_PROJECTS="clang;clang-tools-extra;lld" -DLLVM_ENABLE_RUNTIMES="compiler-rt;libcxx;libcxxabi" -DLIBCXX_ENABLE_SHARED=OFF -DLIBCXX_ENABLE_STATIC_ABI_LIBRARY=ON -DLIBCXXABI_ENABLE_SHARED=OFF -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/fuzzflow-prebuilt/bionic/llvm-build -G "Ninja" ../llvm
/tmp/cmake/cmake-3.13.4-Linux-x86_64/bin/cmake --build . --target install