#!/usr/bin/env bash

WORK=$(pwd)
OUT=$(pwd)/out/

rm -rf $OUT/jazzer
rm -rf $OUT/jazzer_release.tar.gz
rm -rf $OUT/jazzer_standalone.jar
mkdir -p $OUT

cd jazzer
bazel build //:jazzer_release
mv bazel-bin/jazzer_release.tar.gz $OUT
cd $OUT
tar -xvf jazzer_release.tar.gz
cd $WORK
echo 'build completed'