#!/bin/bash

export FLASK_APP=admin/app.py
export FLASK_ENV=development  # Set to 'production' as necessary

# Define the log file location using an environment variable
export LOG_DIR="${AIXCC_CRS_SCRATCH_SPACE:-'/tmp'}/logs"
export LOG_FILE="$LOG_DIR/web_API.log"
export LOG_FILE_POV="$LOG_DIR/pov.log"
export SERVER_PID_FILE="$LOG_DIR/server.pid"

start_admin_api_server() {
	pushd admin
    # Check if the log directory exists, create it if it does not
    if [ ! -d "$LOG_DIR" ]; then
        mkdir -p $LOG_DIR
    fi

    echo "flask run >> "$LOG_FILE" 2>&1 &"
    sleep 3
    # Start the Flask app in the background and redirect stdout and stderr to the log file
    # Start Gunicorn with auto-restart on code changes and log redirection
    python init_db.py

    nohup gunicorn --workers 2 --bind 0.0.0.0:5000 --log-level info \
             --reload --access-logfile "$LOG_FILE" --error-logfile "$LOG_FILE" -p $SERVER_PID_FILE \
             "app:app" &
    # nohup python app.py &
    echo "sleep for a while"
    sleep 3
	popd
}

check_and_restart_api_server_timeout() {
    # Check if the API server is running
    if ! curl -m 10 -s http://localhost:5000/_health > /dev/null; then
        echo "API server is not running. Restarting..."
        # kill any existing API server
        kill -9 $(cat $SERVER_PID_FILE) 2>/dev/null
        sleep 2
        start_admin_api_server
    fi
}

###### Entry point ###########
# Wait until there is at least one Docker image available
while [ $(docker images --format "{{.ID}}" | wc -l) -lt 1 ]; do
    echo "Waiting for Docker images to be available"
    sleep 10
done

# Wait until the command to connect to mydb on port 3306 succeeds
while ! printf "user\npassword\nshow db\n" | curl -sL telnet://mydb:3306 -o /tmp/mydboutput; do
    echo "Waiting for mydb to be available"
    sleep 5
done

touch "$AIXCC_CRS_SCRATCH_SPACE/baseline_signal"
echo "Boot UP CRS" > /tmp/crs.log

echo "[+] Running API server"
start_admin_api_server

# sleep to allow the API server to start
sleep 10
check_and_restart_api_server_timeout

echo "[*] Running bootstrap..."
python3 admin/bootstrap.py

echo "============== [CRS-v1.0.0] Bootstrapping complete. =============="
# Ready to use

mkdir -p "$AIXCC_CRS_SCRATCH_SPACE/merged_seeds"

echo "[*] Preparing to sync code base to commit locator... (Skip Kernel)"
curl -s 'http://crs:5000/projectconfig' | jq .cp_name | grep linux || bash ./admin/scripts/sync_commits.sh


echo "==== [CRS] Running checks for new VDS. ===="

# Fetch the latest VDS
pushd admin
PYTHONPATH="${PYTHONPATH}:$PWD" nohup python scripts/check_pov.py > "$LOG_FILE_POV" 2>&1 &
# Test Resource API
PYTHONPATH="${PYTHONPATH}:$PWD" python tests/test_api.py
popd

while true; do
    if [ -f "$AIXCC_CRS_SCRATCH_SPACE/stop_signal" ]; then
        echo "[X] Stop requested. Exiting..."
        sleep 5
        rm -f "$AIXCC_CRS_SCRATCH_SPACE/stop_signal"
        exit 255
    fi
    sleep 10
done
