#!/bin/bash

# if REAL_DOCKER_HOST ENV is not set, set it to DOCKER_HOST
if [ -z "$REAL_DOCKER_HOST" ]; then
    echo "REAL_DOCKER_HOST is not set, setting it to DOCKER_HOST"
    export REAL_DOCKER_HOST=$DOCKER_HOST
fi

uuid=$(uuidgen)
echo $uuid > .uuid

# if DEBUG ENV is set, then run the following command
if [ "$DEBUG" = "1" ]; then
    echo "DEBUG mode is on"
else
    while [ $(docker images --format "{{.ID}}" | wc -l) -lt 1 ]; do
        echo "Waiting for Docker images to be available"
        sleep 10
    done
    # Wait until the command to connect to mydb on port 3306 succeeds
    while ! printf "user\npassword\nshow db\n" | curl -sL telnet://mydb:3306 -o /tmp/mydboutput; do
        echo "Waiting for mydb to be available"
        sleep 5
    done
fi 

nohup python3 -u watch_and_out.py > out.log 2> error.log &
echo "watch_and_out.py started"
python3 run.py