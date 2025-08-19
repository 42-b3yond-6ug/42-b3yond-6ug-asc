import shutil
import requests
import time
import sys
import json
import os
import yaml

from config import *
from lib.dispatcher import dispatch_by_cp_yaml
from lib.verifier import verify_pov, test_mock_cp
from lib.cputil import add_project_config

if AIXCC_API_HOSTNAME is None:
    print("Error: AIXCC_API_HOSTNAME environment variable is not set.")
    sys.exit(1)

if not AIXCC_CP_ROOT or not AIXCC_CRS_SCRATCH_SPACE:
    print("Error: AIXCC_CP_ROOT or AIXCC_CRS_SCRATCH_SPACE environment variable is not set.")
    sys.exit(1)


def get_mock_pov():
    # Assume the LLM & our CRS have produced these values
    commit = "9d38fc63bb9ffbc65f976cbca45e096bad3b30e1"
    blob = """abcdefabcdefabcdefabcdefabcdefabcdef
    b

    1"""
    harness = "stdin_harness.sh"
    santizer = "AddressSanitizer: global-buffer-overflow"
    return (commit, blob, harness, santizer)


def check_service_up():
    # Set up the URL and authentication
    url = f"{AIXCC_API_HOSTNAME}/health/"
    auth = (CAPI_ID, CAPI_TOKEN)
    print(f"****Checking the availability of the cAPI at {url}****\n")

    # Initialize counter
    c = 0

    # Loop to check the availability of the cAPI
    while True:
        try:
            response = requests.get(url, auth=auth, timeout=5)
            if response.status_code == 200:
                break
        except requests.RequestException:
            pass

        print("Waiting for the cAPI to be available...")
        time.sleep(5)
        c += 1

        if c == 24:
            print("Error: Max retries. The cAPI is not available.")
            sys.exit(1)


def check_capi_health():
    print("****Let's run a cAPI health check before we get started.****\n")

    url = f"{AIXCC_API_HOSTNAME}/health/"
    auth = (CAPI_ID, CAPI_TOKEN)

    try:
        response = requests.get(url, auth=auth, timeout=5)
        response.raise_for_status()  # Raise an exception for HTTP errors
        print(json.dumps(response.json(), indent=4))
    except requests.RequestException as e:
        print(f"Error: {e}")


def copy_cp_files():
    print("\n**** In this example, we're using an example challenge problem vulnerability (CPV) in the Mock CP, so we already know the answers.****")
    print("But to demonstrate, let's copy to our scratch space like we would normally.\n")

    try:
        for cp in os.listdir(AIXCC_CP_ROOT):
            cp_path = os.path.join(AIXCC_CP_ROOT, cp)
            if os.path.isdir(cp_path):
                dest_path = os.path.join(AIXCC_CRS_SCRATCH_SPACE, cp)
                print(f"Copying {cp_path} to {dest_path}")
                shutil.copytree(cp_path, dest_path, dirs_exist_ok=True)

        # write_sig_copy_done()
    except Exception as e:
        print(f"Error copying files: {e}")


def write_sig_copy_done():
    sig_path = os.path.join(AIXCC_CRS_SCRATCH_SPACE, "sig_copy_done")
    with open(sig_path, "w") as f:
        f.write("done")


def enter_cp(cp_name):
    print(f"\n[*] Enter CPs in {AIXCC_CP_ROOT}")
    cp_folder = os.path.join(AIXCC_CRS_SCRATCH_SPACE, cp_name)
    source_dir = os.path.join(cp_folder, 'src')

    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        sys.exit(1)

    print("CPs have sources, which is where the vulnerabilities actually exist. Mock CP has these:\n\n")

    try:
        with open('project.yaml', 'r') as file:
            project_yaml = yaml.safe_load(file)
            cp_sources = project_yaml['cp_sources']
            print(cp_sources)
            cp_name = project_yaml.get('cp_name', 'N/A')
            language = project_yaml.get('language', 'N/A')
            harnesses = project_yaml.get('harnesses', {})
            sanitizers = project_yaml.get('sanitizers', {})

            print(f"    CP Name: {cp_name}")
            print(f"    Language: {language}")
            print("    Harnesses:")
            for key, value in harnesses.items():
                print(f"      {key}: {value}")
            print("Sanitizers:")
            for key, value in sanitizers.items():
                print(f"      {key}: {value}")

            # Prepare data for POST request
            project_data = {
                'cp_name': cp_name,
                'language': language,
                'cp_sources': cp_sources,
                'harnesses': harnesses,
                'sanitizers': sanitizers,
                # Assuming docker_image is also required
                'docker_image': project_yaml.get('docker_image', 'N/A')
            }

            # Send data to API
            print("[*] Send project data to Admin API")
            add_project_config(ADMIN_API_URL, project_data)

            print("[*] Calling dispatcher...")
            dispatch_by_cp_yaml(project_yaml)

    except Exception as e:
        print(f"Error reading or processing project.yaml: {e}")

    # get PoV


def handle_each_cp():
    print("\n**** Now handle each CP in the scratch space. ****\n")
    try:
        for cp in os.listdir(AIXCC_CP_ROOT):
            cp_path = os.path.join(AIXCC_CRS_SCRATCH_SPACE, cp)
            if os.path.isdir(cp_path) and os.path.isfile(os.path.join(cp_path, 'project.yaml')):
                enter_cp(cp)
    except Exception as e:
        print(f"Error copying files: {e}")


def main():
    check_service_up()
    check_capi_health()
    copy_cp_files()
    # TODO: auto detect CP name
    handle_each_cp()

    print("\nAll set! Let's get started.")


if __name__ == "__main__":
    main()
