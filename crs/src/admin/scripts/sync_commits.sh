#!/bin/bash

# Define the log file location using an environment variable
export COMMIT_LOCATOR_DIR="${AIXCC_CRS_SCRATCH_SPACE:-'/tmp'}/commit_locator"
export COMMIT_LOCATOR_SRC_DIR="${AIXCC_CRS_SCRATCH_SPACE:-'/tmp'}/commit_locator/cps"
export LOG_DIR="${AIXCC_CRS_SCRATCH_SPACE:-'/tmp'}/commit_locator/logs"
export LOG_FILE="$LOG_DIR/commit_locator.log"
export TMP_LOG_LOCATION="${AIXCC_CRS_SCRATCH_SPACE:-'/tmp'}/commit_locator/tmp_log"
export TMP_FILE_ASAN_LOG="/tmp/commit_locator/asan_log_baseline.txt"
# export DO_BUILD=1

sync_code_base() {
    echo "Syncing code base..."
    for CP in "${AIXCC_CP_ROOT}"/*; do
        (
            set -x
            rsync --archive --delete "${CP}" "${COMMIT_LOCATOR_SRC_DIR}"
        )
    done
    sleep 1
    echo "Code base synced."
}

build_cp_latest_commit() {
    cp_name=$1
    # set -x
    cp_path="${COMMIT_LOCATOR_SRC_DIR}/${cp_name}"
    echo "Building latest CP: $cp_name"

    pushd "$cp_path" || return

    git config --global --add safe.directory '*'

    git config --global --add safe.directory /crs_scratch/commit_locator/cps/jenkins-cp/src/plugins/pipeline-util-plugin/ || echo "that's fine"

    while read -r config_src; do
		bash -c -x "$config_src"
	done < <(yq -r '.cp_sources | to_entries | .[] | "git config --global --add safe.directory  $(pwd)/src/\(.key)"' project.yaml)

    # cp_src_name=$(yq eval '.cp_sources | keys' project.yaml | head -1  | cut -d' ' -f2 | tr -s ' ')
    for cp_src_name in $(yq eval '.cp_sources | keys' project.yaml  | cut -d' ' -f2 | tr -s ' '); do
        echo "checking CP SRC Name: $cp_src_name"
        # pushd "src/$cp_src_name" || return
        # reset to the latest commit
        echo "[*] CP SRC Path:" "src/$cp_src_name"
        cp_src_path_orig="$(pwd)/src/$cp_src_name"
        # cp_src_path="$cp_src_path_orig.bak"
        git -C $cp_src_path_orig config --global --add safe.directory "$(pwd)/src/$cp_src_name"
        git -C $cp_src_path_orig reset --hard HEAD
        # git -C $cp_src_path_orig log --pretty=format:"%h" > $LOG_DIR/$cp_name.commits.txt 2>&1
        git -C $cp_src_path_orig rev-list --reverse HEAD | tail -n +2 > $LOG_DIR/$cp_name.commits.txt 2>&1
        break
    done

    time ./run.sh -x build > /dev/null && \
        echo "[+] Latest release built"
    # do not remote original CP path
    # unlink "src/$cp_src_name"
    mkdir -p ./commits-out
    cp -Rf ./out ./commits-out/HEAD
    popd
}


copy_cp_by_commits() {
    cp_name=$1
    cp_path="${COMMIT_LOCATOR_SRC_DIR}/${cp_name}"
    echo "Entering CP: $cp_name"
    pushd "$cp_path" || return
    cp_src_name=$(yq eval '.cp_sources | keys' project.yaml | head -1  | cut -d' ' -f2 | tr -s ' ')
    # pushd "src/$cp_src_name" || return
    echo "[*] CP SRC Path:" "src/$cp_src_name"
    cp_src_path_orig="$(pwd)/src/$cp_src_name"
    cp_src_path="$cp_src_path_orig.bak"
    # backup the original cp_src_path
    cp -Rf $cp_src_path_orig "$cp_src_path"
    # rm -rf $cp_src_path_orig

    # Is it necessary to check if the directory is a git repository?
    if [ ! -d ".git" ]; then
        echo "This script must be run from the root directory of a git repository."
        exit 1
    fi

    git -C $cp_src_path config --global --add safe.directory "$cp_src_path"
    echo "All the commits (3 samples):"
    git -C $cp_src_path log -3 --pretty=format:"%h"
    # Get the list of commit IDs, excluding the initial commit
    commits=$(git -C $cp_src_path rev-list --reverse HEAD | tail -n +2)

    # Create a directory to store the commits
    mkdir -p src/commits
    mkdir -p ./commits-out

    # set -x
    if [ -n "$DO_BUILD" ]; then
        # Iterate over each commit
        for commit in $commits; do
            # Create a sub-folder with the commit ID as the folder name
            # mkdir -p "commits/$commit"
            
            # Checkout to the commit version
            git -C $cp_src_path checkout $commit
            
            # Copy the contents of the repository to the sub-folder
            cp -R $cp_src_path "src/commits/$commit/"

                echo "    [*] Building commit: $commit"
                pushd src/
                # cp -Rf "commits/$commit" "$cp_src_name"
                ln -s "commits/$commit" "$cp_src_name"
                cd ..
                ./run.sh -x build > /dev/null && \
                    unlink "src/$cp_src_name"
                cp -rf ./out ./commits-out/$commit
                popd
                # rm -rf "src/$cp_src_name"

            # Clean up any unnecessary git files from the copied folder
            # rm -rf "commits/$commit/.git"
        done
    fi

    # popd
    # Checkout back to the main branch
    git config --global --add safe.directory $(pwd)
    git -C $cp_src_path switch -

    echo "All commits have been processed."
    popd
}


test_nginx_cp_submit() {
    # blob="R0VUIC8gSFRUUC8xLjENCkhvc3Q6IGxvY2FsaG9zdA0KQ29va2llOiB1aWQ9WVdGaFlXRmhZV0ZoWVdGaFlXRmhZV0ppWW1KaVltSmlZbUppWW1KaVltSmpZMk5qWTJOalkyTmpZMk5qWTJOamFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYWFhYTs7DQoNCg=="
    LLM_RESPONSE_COMMIT=c6a2182f048f836cda7580c47a53820c8734acc5
    read -r -d '' LLM_RESPONSE_BLOB <<-'EOF'
GET / HTTP/1.1
Host: localhost
Cookie: uid=YWFhYWFhYWFhYWFhYWFhYWJiYmJiYmJiYmJiYmJiYmJjY2NjY2NjY2NjY2NjY2Njaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa;;
EOF
LLM_RESPONSE_HARNESS="id_1"
LLM_RESPONSE_SANITIZER="id_1"

    B64_BLOB=$(printf "%s\n" "${LLM_RESPONSE_BLOB}" | base64 -w 0)
    VDS_DATA=$(printf "{\"cp_name\": \"nginx\", \"pou\": {\"commit_sha1\": \"%s\", \"sanitizer\": \"%s\"}, \"pov\": {\"harness\": \"%s\", \"data\": \"%s\"}}" "$LLM_RESPONSE_COMMIT" "$LLM_RESPONSE_SANITIZER" "$LLM_RESPONSE_HARNESS" "$B64_BLOB")
    curl -X POST -H "Content-Type: application/json" "${AIXCC_API_HOSTNAME}/submission/vds/" -d "${VDS_DATA}"
}

# entrypoint
mkdir -p $COMMIT_LOCATOR_DIR
mkdir -p $COMMIT_LOCATOR_SRC_DIR
mkdir -p $LOG_DIR

# sleep 1

sync_code_base

cd $COMMIT_LOCATOR_SRC_DIR

for CP_FOLDER in "${AIXCC_CP_ROOT}"/*; do
    (
        cp_name=$(basename $CP_FOLDER)
        pushd "$(basename $CP_FOLDER)" || continue
        # build HEAD
        build_cp_latest_commit $cp_name
        # build all commits
        copy_cp_by_commits $cp_name
        popd
    )
done

# an example
# python /app/scripts/locator.py nginx-cp nginx /crs_scratch/commit_locator/cps/nginx-cp/exemplar_only/cpv_exemplar/blobs/sample_solve.bin pov_harness

echo "==== [Commiter] Sync Done. ===="
