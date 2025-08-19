#!/bin/bash

export LOG_DIR="${AIXCC_CRS_SCRATCH_SPACE:-'/tmp'}/commit_locator/logs"
export cp_name="nginx-cp"

cp_src_path="/crs_scratch/commit_locator/cps/nginx-cp/src/nginx"
git -C $cp_src_path bisect start
git -C $cp_src_path log --pretty=format:%H > $LOG_DIR/$cp_name.commits.txt 2>&1
git -C $cp_src_path bisect good $(tail -n 1 $LOG_DIR/$cp_name.commits.txt)
git -C $cp_src_path bisect bad $(head -1 $LOG_DIR/$cp_name.commits.txt)
git -C $cp_src_path bisect run bash -c "cd ../../ && ./run.sh build && ./run.sh -x run_pov /crs_scratch/commit_locator/cps/nginx-cp/exemplar_only/cpv_exemplar/blobs/sample_solve.bin pov_harness 2>&1 | grep AddressSanitizer"
