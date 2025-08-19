#!/bin/bash

echo "=== Boot UP Static Analysis ====" > /tmp/static.log

# Wait until there is at least one Docker image available
while [ $(docker images --format "{{.ID}}" | wc -l) -lt 1 ]; do
    echo "Waiting for Docker images to be available"
    sleep 10
done

for cp_proj in `ls ${AIXCC_CP_ROOT}/` ; do [ -f "${AIXCC_CP_ROOT}/$cp_proj/project.yaml" ] && python3 run.py "$AIXCC_CP_ROOT/$cp_proj" ; done