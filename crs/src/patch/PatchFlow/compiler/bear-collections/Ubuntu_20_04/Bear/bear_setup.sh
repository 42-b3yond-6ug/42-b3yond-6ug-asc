#!/bin/bash
export SOURCE_DIR="$(pwd)"

cp $SOURCE_DIR/build/stage/bin/bear /usr/local/bin/
cp -r $SOURCE_DIR/build/stage/lib/bear /usr/local/lib/ 