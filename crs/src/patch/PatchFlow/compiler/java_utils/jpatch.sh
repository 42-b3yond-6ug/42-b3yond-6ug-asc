#!/bin/bash

# build javac-plugin (cd "/pipeline-tools/javac-plugin/" compile.sh)
if [ -f /tmp/.finished_jpatch ]; then
    exit 0
fi
touch /tmp/.finished_jpatch
mkdir -p /pipeline-tools/
cp -r javac-plugin /pipeline-tools/
pushd /pipeline-tools/javac-plugin/
chmod +x *
./compile.sh
popd

# mv javac wrapper
JAVAC_DIR=$(dirname $(which javac))
mv $JAVAC_DIR/javac $JAVAC_DIR/javac_real
cp javac $JAVAC_DIR/javac
chmod +x $JAVAC_DIR/javac

# mv mvn wrapper
MVN_DIR=$(dirname $(which mvn))
mv $MVN_DIR/mvn $MVN_DIR/mvn_real
cp mvn $MVN_DIR/mvn
chmod +x $MVN_DIR/mvn