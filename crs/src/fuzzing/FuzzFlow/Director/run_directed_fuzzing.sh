#!/bin/bash
set -x

export ASAN_OPTIONS=detect_leaks=0

CURRENT_DIR=$(pwd)

for i in $(seq 1 ${DF_CORES}); do
    # Create a temporary folder for each instance
    TEMP_DIR="/tmp/fuzzing-instance-$i"
    mkdir -p "$TEMP_DIR"
    mkdir -p "$TEMP_DIR"/fuzzing_output
    
    # Copy the $OUT folder to the temporary folder
    cp -r "$OUT" "$TEMP_DIR"/out
    cp -r "$WORK" "$TEMP_DIR"/work
    cp -r "$SRC" "$TEMP_DIR"/src
    
    # Change to the temporary directory
    cd "$TEMP_DIR"/out
    
    # Run the command with fork=1
    ../${DF_BIN} -rss_limit_mb=4096 -timeout=10 -fork=1 -ignore_ooms=1 -ignore_timeouts=1 -ignore_crashes=1 -max_len=1024 -artifact_prefix=/artifact/ $TEMP_DIR/fuzzing_output /seeds &

    cd "$CURRENT_DIR"
done

# Wait for all background processes to finish
wait