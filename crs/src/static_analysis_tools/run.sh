#!/bin/bash
set -e

# Function to get the container ID
get_container_id() {
    docker ps | grep 'crs-static-analysis' | awk '{print $1}'
}

# Loop until the container ID is found
while [ -z "$(get_container_id)" ]; do
    echo "Waiting for 'crs-static-analysis' container to start..."
    sleep 1
done

if [ -n "$CR_PAT" ]; then
    docker exec -it -w $1 $(get_container_id) bash -c "docker login ghcr.io -u USERNAME -p $CR_PAT && make docker-pull"
fi
# Execute the command once the container is found
docker exec -it $(get_container_id) python3 run.py $1

