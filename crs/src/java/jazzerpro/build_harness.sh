#!/usr/bin/env bash

WORK=$(pwd)
OUT=$(pwd)/out/
PROJECTS=(jenkins-fuzz activemq-fuzz nacos-fuzz oss-fuzz)

rm -rf $OUT/classpath/
mkdir -p $OUT/classpath/

for PROJECT in ${PROJECTS[@]}; do
    for HARNESS in "$PROJECT"/*; do
        HARNESS_NAME=$(basename $HARNESS)
        cd $HARNESS
        mvn clean package -DskipTests
        cp "target/$HARNESS_NAME-1.0.jar" "$OUT/classpath/$HARNESS_NAME.jar"
        echo "build $HARNESS_NAME completed"
        cd $WORK
    done
done