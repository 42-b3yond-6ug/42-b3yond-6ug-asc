
import json
import requests


def post_baselinepov(filename, cp_name, harness_name):
    url = "http://crs:5000/bselinepov"
    headers = {
        "Content-Type": "application/json"
    }
    data = {
        "filename": filename,
        "cp_name": cp_name,
        "harness_name": harness_name,
        "ErrlogSample": "Error log example here",
        "reported": False,
        "PoVReproducible": False,
        "PoVVerified": False
    }
    response = requests.post(url, headers=headers, json=data)

    if response.status_code == 200 or response.status_code == 201:
        # Assuming the API returns a JSON with an 'id' field
        id = response.json().get('id', 0)  # Default to 0 if 'id' is not present
        return id
    else:
        print(f"Failed to post data, status code: {response.status_code}")
        return 0


def put_reproducible_baselinepov(id, new_reproducible, new_errlog_sample):
    url = f"http://crs:5000/bselinepov/{id}"
    headers = {
        "Content-Type": "application/json"
    }

    # Prepare JSON data for the PUT request
    data = {
        "PoVReproducible": new_reproducible,
        "ErrlogSample": new_errlog_sample
    }

    # Convert dict to JSON string
    json_payload = json.dumps(data)

    # Send the PUT request
    response = requests.put(url, headers=headers, data=json_payload)

    if response.status_code == 200 or response.status_code == 201:
        print("Update successful.")
    else:
        print(f"Failed to update, status code: {response.status_code}")

