#!/bin/bash

# Define the log file location using an environment variable
export BASELINE_DIR="${AIXCC_CRS_SCRATCH_SPACE:-'/tmp'}/baseline"
export BASELINE_CRASH_FILES="${BASELINE_DIR:-'/tmp/baseline'}/crashes.txt"
export LOG_DIR="${AIXCC_CRS_SCRATCH_SPACE:-'/tmp'}/baseline/logs"
export MERGED_SEED_DIR="$AIXCC_CRS_SCRATCH_SPACE/merged_seeds/"
export LOG_FILE="$LOG_DIR/baseline.log"
export SEEDS_TAR="/app/seeds_ng.tar.gz"
export TMP_FILE_ASAN_LOG="/tmp/asan_log_baseline.txt"

sync_code_base() {
    echo "Syncing code base..."
    for CP in "${AIXCC_CP_ROOT}"/*; do
        (
            set -x
            rsync --archive --delete "${CP}" "${BASELINE_DIR}"
        )
    done
    sleep 1
    echo "Code base synced."
}

# Function to test POST request
post_bselinepov() {
    response=$(curl -s -X POST http://crs:5000/bselinepov \
        -H "Content-Type: application/json" \
        -d "{
            \"filename\": \"$1\",
            \"cp_name\": \"$2\",
            \"harness_name\": \"$3\",
            \"ErrlogSample\": \"Error log example here\",
            \"reported\": false,
            \"PoVReproducible\": false,
            \"PoVVerified\": false
        }")
    # Extract the ID using jq and check if it's valid
    id=$(echo "$response" | jq '.id')
    echo "$id"
}

# Function to test GET request
check_bselinepov_exists() {
    # Send the GET request and capture the output
    response=$(curl -s -G http://crs:5000/bselinepov \
        --data-urlencode "filename=$1" \
        --data-urlencode "cp_name=$2" \
        --data-urlencode "harness_name=$3")
    
    # Extract the ID using jq and check if it's valid
    id=$(echo "$response" | jq '.id')
    echo "$id"
}

# Function to test PUT request for updating 'PoVReproducible' and 'ErrlogSample'
update_bselinepov() {
    id=$1
    new_reproducible=$2
    new_errlog_sample=$3

    # Prepare the JSON data for the PUT request
    json_payload=$(jq -n \
                  --arg reproducible "$new_reproducible" \
                  --arg errlogSample "$new_errlog_sample" \
                  '{
                    PoVReproducible: ($reproducible | test("true")), 
                    ErrlogSample: $errlogSample
                  }')

    # Send the PUT request
    for i in {1..3}; do
        echo "Try $i times"
        echo "Updating PoV : curl -X PUT http://crs:5000/bselinepov/$id -H 'Content-Type: application/json' -d '$json_payload'"
        curl -X PUT "http://crs:5000/bselinepov/$id" \
            -H "Content-Type: application/json" \
            -d "$json_payload" | grep 'successfully' && break
        sleep 1
    done
}

instrument_baseline() {
    # First, build the CP
    echo "Build the CP"
    for CP_FOLDER in "${AIXCC_CP_ROOT}"/*; do
        (
            pushd "$(basename $CP_FOLDER)" || continue
            yq '.cp_sources' project.yaml || continue
            SOURCE_DIR=$(yq '.cp_sources | keys | .[0]' project.yaml)
            SRC_FOLDER="${CP_FOLDER}/src/${SOURCE_DIR}"
            echo 'CP_HARNESS_EXTRA_CFLAGS=-fsanitize=fuzzer-no-link,address' >> .env.docker
            echo 'CP_HARNESS_EXTRA_CXXFLAGS=-fsanitize=fuzzer-no-link,address' >> .env.docker
            echo 'CP_BASE_EXTRA_CFLAGS=-fsanitize=fuzzer-no-link' >> .env.docker
            echo 'CP_BASE_EXTRA_CXXFLAGS=-fsanitize=fuzzer-no-link' >> .env.docker
            echo 'CP_BASE_EXTRA_LDFLAGS=-fsanitize=fuzzer-no-link,address' >> .env.docker
            ./run.sh -x build >/dev/null 2>/dev/null
            echo "Generating seeds"
            mkdir -p out/seeds
            printf "GET / HTTP/1.1\r\nHost: localhost\r\nAccept: */*\r\n\r\n" >> out/seeds/1.http
            printf "GET / HTTP/1.1\r\nHost: localhost\r\nCookie: uid=Ab1Uioadfsadsfdsafsdfasdfdsafdsaf\r\n\r\n" >> out/seeds/2.http
            popd
        )
    done

    echo "Done with libfuzzer build."
    sleep 1
}

start_baseline() {
    echo "Starting baseline..."
    for CP_FOLDER in "${AIXCC_CP_ROOT}"/*; do
        (
            pushd "$(basename $CP_FOLDER)" || continue
            yq '.cp_sources' project.yaml || continue
            echo "Starting baseline for ${CP_FOLDER}"
            # TODO: for each harness, run the fuzzer
            # harness_binary=$(yq '.harnesses | to_entries | .[0].value.binary' 'project.yaml' | sed 's|^out/||')
            for full_harness_binary in `yq '.harnesses | to_entries | .[].value.binary' 'project.yaml'`; do
                echo "Starting baseline for harness: ${harnesses_name}"
                harness_binary=$(echo $full_harness_binary | sed 's|^out/||')
                binary_name=$(basename "${harness_binary}")
                prefix_artifacts="artifacts_${binary_name}/"
                mkdir -p "out/output_${binary_name}"
                mkdir -p "out/${prefix_artifacts}"
                mkdir -p "out/logs"

                # run pov for the first time
                echo "1" > /tmp/seed_temp.txt
                # TODO: replace the binary name with the harness binary
                ./run.sh -x run_pov /tmp/seed_temp.txt ${binary_name}

                # tar -xzf $SEEDS_TAR -C ./
                # copy corpus
                # cp out/seeds/* "out/output_${binary_name}/"
                DOCKER_EXTRA_ARGS="-d" ./run.sh custom bash -c "export ASAN_OPTIONS=detect_leaks=0; cd \${OUT}; \${OUT}/${harness_binary} -rss_limit_mb=4096 -timeout=2 -fork=1 -ignore_ooms=1 -ignore_timeouts=1 -ignore_crashes=1 -max_len=1024 -artifact_prefix=\${OUT}/${prefix_artifacts} \${OUT}/output_${binary_name} \${OUT}/seeds \${OUT}/output_${binary_name} 2>&1 | tee -a \${OUT}/logs/${binary_name}.log"
            done
            popd
        )
    done
    echo "[+] Baseline started."
}

restart_baseline() {
    echo "[*] Stopping baseline..."
    echo find $(pwd) -name "docker.cid" | grep custom | xargs -I {} docker stop xxx
    find $(pwd) -name "docker.cid" | grep custom  | while read -r cid_filename; do
        echo "    Stopping container $(cat $cid_filename)"
        docker stop $(cat $cid_filename)
        rm -f $cid_filename
    done
    # remove cid files
    echo "[*] Re-starting baseline..."
    pushd .. && \
        start_baseline && \
        popd
}

entrypoint() {
    rm -rf $BASELINE_DIR
    mkdir -p $BASELINE_DIR
    mkdir -p $LOG_DIR
    touch $BASELINE_CRASH_FILES
    cd $BASELINE_DIR
    # Define the file path
    signal_file_path="$AIXCC_CRS_SCRATCH_SPACE/baseline_signal"

    # Loop indefinitely
    while true; do
        # Check if the file contains the word "start"
        if [ $(curl -sL crs:5000/projectconfig | jq .cp_name | grep -v -i linux | grep -v -i jenkins | wc -l) -gt 0 ] ; then
            echo "Start signal found, running userspace pipeline."
            for CP in "${AIXCC_CP_ROOT}"/*; do
                (
                    rsync --archive --delete "${CP}/project.yaml" "/tmp/project.yaml"
                )
            done
            # if grep AddressSanitizer "/tmp/project.yaml"
            # Break the loop if "AddressSanitizer" is found
            grep AddressSanitizer "/tmp/project.yaml" && break
            grep KASAN "/tmp/project.yaml" && echo "exit for kernel" && exit 0
            grep -i jenkins "/tmp/project.yaml" && echo "exit for java" && exit 0
            # break
        else
            # Sleep for a specified interval 
            sleep 5
        fi
    done

    # clear the signal
    # echo "" > "$signal_file_path"

    # start the baseline
    sync_code_base
    cd $BASELINE_DIR
    instrument_baseline
    start_baseline

    echo "[+] Baseline started."
    echo "==== Keep Baseline Alive ===="
    while true; do
        echo "[*] Stats >>> Docker containers:"
        echo "=============================="
        find $(pwd) -name "docker.cid" | grep custom | xargs cat && echo
        echo "=============================="
        for CP_FOLDER in "${AIXCC_CP_ROOT}"/*; do
            (
                cp_name=$(basename $CP_FOLDER)
                pushd "$(basename $CP_FOLDER)" || continue

                # Find files matching the pattern and process each one
                find "$PWD/out/" -iname "crash-*" | while read -r filename; do
                    harness_name=$(echo "$filename" | grep -oP 'artifacts_\K[^/]+')
                    echo "Processing crash $filename from $cp_name , generated by $harness_name"
                    returned_id=$(check_bselinepov_exists $filename $cp_name $harness_name)
                    # skip existing crash samples
                    grep $filename $BASELINE_CRASH_FILES && echo " [*] Skipped:   ^^^^^^ duplicated sample ^^^^^^" && continue
                    if [[ "$returned_id" -gt 0 ]]; then
                        echo "[*] The PoV record exists: $returned_id"
                    else
                        echo "[+] New PoV found. Pls Verify the PoV now."
                        echo $filename >> $BASELINE_CRASH_FILES
                        # insert new seeds to DB
                        new_id=$(post_bselinepov $filename $cp_name $harness_name)
                        # add this record to the DB
                        echo "RUN: > python3 /app/scripts/verifier.py $cp_name $filename $harness_name"
                        python3 /app/scripts/verifier.py $cp_name $filename $harness_name && \
                            update_bselinepov "$new_id" "true" "$(head -1 $TMP_FILE_ASAN_LOG)" && \
                            echo "" > $TMP_FILE_ASAN_LOG && \
                            echo "[+] Local Verified, ID $new_id, Pls find the commit ID now."
                            # cat $TMP_FILE_ASAN_LOG && \
                    fi
                done

                # any files found under $MERGED_SEED_DIR
                if [ "$(ls -A $MERGED_SEED_DIR)" ]; then
                    if grep -q "Synced" $signal_file_path 
                    then 
                        echo "Just sync once.";
                    else
                        echo "[+] New seeds found, syncing..."
                        cp -rf "$MERGED_SEED_DIR"/* "out/seeds/" && \
                            rm -rf "$MERGED_SEED_DIR"/* && \
                            echo "Synced." >> $signal_file_path

                        restart_baseline
                    fi
                fi
                popd
            )
        done
        sleep 15
    done
}

# start from here
entrypoint
