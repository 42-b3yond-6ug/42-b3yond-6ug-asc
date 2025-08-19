# libprotobuf-mutator

# Usage

## Initial compile:

```sh
mkdir build
cd build
cmake .. \
    -GNinja -DCMAKE_C_COMPILER=clang \
    -DCMAKE_CXX_COMPILER=clang++ \
    -DLIB_PROTO_MUTATOR_DOWNLOAD_PROTOBUF=ON # if debug add -DCMAKE_BUILD_TYPE=Debug
ninja aixcc/libaixccfuzzer.a
```

Alternatively,
```sh
mkdir build
./link.py --output ./build/libaixcc.a
```

## Incremental compile with a new protobuf file:

```sh
./link.py --protobuf <path-to-file.proto> --output ./build/libaixcc.a
```

## Test libraries:

```sh
cd build
clang++ -c ../test/test.cpp -o test.o
clang++ -fsanitize=fuzzer-no-link test.o libaixcc.a -o test
```
