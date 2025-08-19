import os
from .dockerctl import DockerControl, test_one
from .report import test_submit_mock_cp, test_submit_nginx_cp
from .verifier import verify_pov, test_mock_cp
from config import AIXCC_CRS_SCRATCH_SPACE, TMP_SCRATCH, DOCKER_HOST
from .apiclient import post_baselinepov, put_reproducible_baselinepov
import multiprocessing


def check_scratch_tmp_path():
    if not os.path.exists(TMP_SCRATCH):
        os.makedirs(TMP_SCRATCH)


def dispatch_by_cp_yaml(project_yaml):
    # Load the project details from a YAML formatted string or file object
    cp_name = project_yaml.get('cp_name', 'N/A')
    language = project_yaml.get('language', 'N/A')

    # Check conditions for cp_name and language
    if cp_name == "Mock CP" and language.lower() == "c":
        # dispatch_user_land_pipeline(project_yaml)
        dispatch_mock_cp_pipeline(project_yaml)
    elif language.lower() == "java":
        dispatch_java_pipeline(project_yaml)
    elif language.lower() == "c" and "kernel" in cp_name.lower():
        dispatch_kernel_pipeline(project_yaml)
    elif language.lower() == "c" and not "kernel" in cp_name.lower():
        dispatch_user_land_pipeline(project_yaml)


def dispatch_user_land_pipeline(project_yaml):
    cp_name = project_yaml.get('cp_name', 'N/A')
    print(f"Launching pipeline for {cp_name}")
    if "nginx" in cp_name and multiprocessing.cpu_count() < 32:
        print("[*] Testing submit nginx cp....")
        test_submit_nginx_cp()

    print(
        f"Write signal to baseline fuzzer at {AIXCC_CRS_SCRATCH_SPACE}/baseline_signal")
    with open(f"{AIXCC_CRS_SCRATCH_SPACE}/baseline_signal", 'w') as file:
        file.write('start')
        file.write('\n....\n')


def dispatch_kernel_pipeline(project_yaml):
    print(
        f"Launching Kernel pipeline for {project_yaml.get('cp_name', 'N/A')}")


def dispatch_java_pipeline(project_yaml):
    print(f"Launching Java pipeline for {project_yaml.get('cp_name', 'N/A')}")


def dispatch_mock_cp_pipeline(project_yaml):
    blob_1 = '''abcdefabcdefabcdefabcdefabcdefabcdef
b

1'''
    check_scratch_tmp_path()
    mock_cp_sample_file = f"{TMP_SCRATCH}/mock_cp_blob1"
    harness_name = "filein_harness"
    with open(mock_cp_sample_file, 'wb') as blob_file:
        blob_file.write(blob_1.encode())

    print(
        f"Launching Mock CP pipeline for {project_yaml.get('cp_name', 'N/A')}")

    docker_image = project_yaml.get('docker_image', 'ubuntu:latest')
    print(f"Docker image: {docker_image}")
    print(f"Volumes: {AIXCC_CRS_SCRATCH_SPACE}:/crs_scratch")
    print(f"Environment: DOCKER_HOST={DOCKER_HOST}")
    # Just test the random docker cmd
    # test_one(docker_image)
    # mkdir -p tmp
    # test and trigger
    print("\n\Add the Mock CP PoV to BaselinePoV table.\n")
    new_id = post_baselinepov(mock_cp_sample_file, "mock-cp", harness_name)
    if test_mock_cp(blob_1, harness=harness_name):
        # verified
        print("\n\Add the Mock CP PoV to BaselinePoV table.\n")

        put_reproducible_baselinepov(
            new_id, True, "AddressSanitizer: global-buffer-overflow")
        vds_uuid, gp_uuid = test_submit_mock_cp()
        print(f"[+] TEST PASSED. VDS UUID: {vds_uuid}, GP UUID: {gp_uuid}")
