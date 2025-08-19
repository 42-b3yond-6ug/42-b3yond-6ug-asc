#!/usr/bin/env bash

WORK=$(pwd)
OUT=$(pwd)/out/
DATA=$(pwd)/data/
PROJECTS=(jenkins-fuzz activemq-fuzz nacos-fuzz)

rm -rf $OUT
rm -rf $DATA/results.json

for PROJECT in ${PROJECTS[@]}; do
    for HARNESS in "$PROJECT"/*; do
        HARNESS_NAME=$(basename $HARNESS)
        cd $HARNESS
        mvn clean
        echo "clean $HARNESS_NAME completed"
        cd $WORK
    done
done