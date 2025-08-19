#!/bin/bash
set -e

# Function to get the container ID
get_mysql_container_id() {
    docker ps | grep 'asc-crs-42-b3yond-6ug' | grep 'mysql\:5.7' | awk '{print $1}'
}

get_static_container_id() {
    docker ps | grep 'crs-static-analysis' | awk '{print $1}'
}

# Loop until the container ID is found
while [ -z "$(get_mysql_container_id)" ] || [ -z "$(get_static_container_id)" ]; do
    echo "Waiting for 'mysql' or 'crs-static-analysis' container to start..."
    sleep 1
done

# Execute the command once the container is found

suft_output=$(docker exec -it -e MYSQL_PWD=password $(get_mysql_container_id) mysql -uuser db -e "SELECT * FROM SUFT;")
cp_name=`echo "$suft_output" | grep "/crs_scratch" | awk -F '|' 'NR == 1 {gsub(/ /, ""); print $3}'`
if [ -z "$cp_name" ]; then
	echo "$suft_output"
    echo "No results in database"
	exit 1
fi

echo "cp_name: $cp_name"
output_dir="results/$cp_name"
mkdir -p $output_dir

echo "$suft_output" > "$output_dir/SUFT.txt"
echo "$suft_output" | grep "/crs_scratch" | awk -F '|' '{gsub(/ /, ""); print $7}' | xargs -I {} cp {} "$output_dir"
docker cp $(get_static_container_id):/app/logs "$output_dir/logs"

pushd results
	tar zcvf "$cp_name.tar.gz" "$cp_name/"
popd

sudo rm -rf $output_dir
