#!/bin/bash
export SOURCE_DIR="$(pwd)"
cp $SOURCE_DIR/stage/usr/local/bin/* /usr/local/bin/
cp -r $SOURCE_DIR/stage/usr/local/lib/bear/ /usr/local/lib/

