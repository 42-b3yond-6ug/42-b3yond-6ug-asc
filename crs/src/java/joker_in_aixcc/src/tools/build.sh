#!/bin/bash

# build javac-plugin (cd "/pipeline-tools/javac-plugin/" compile.sh)
pushd /pipeline-tools/javac-plugin/
./compile.sh
popd
# mv javac wrapper
JAVAC_DIR=$(dirname $(which javac))
mv $JAVAC_DIR/javac $JAVAC_DIR/javac_real
mv /tmp/javac $JAVAC_DIR/javac
chmod +x $JAVAC_DIR/javac

# mv mvn wrapper
MVN_DIR=$(dirname $(which mvn))
mv $MVN_DIR/mvn $MVN_DIR/mvn_real
mv /tmp/mvn $MVN_DIR/mvn
chmod +x $MVN_DIR/mvn



