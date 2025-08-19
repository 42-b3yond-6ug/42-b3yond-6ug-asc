import shutil
import subprocess
import tempfile
import argparse
import sys
import os
import re

TMP_FILE_ASAN_LOG = os.environ.get(
    "TMP_FILE_ASAN_LOG", "/tmp/asan_log_baseline.txt")


def check_first_run():
    first_run_file = "/tmp/baseline_first_verify.sig"
    if os.path.exists(first_run_file):
        return False

    with open(first_run_file, 'w') as f:
        f.write("This is the first run.\n")
    return True


def verify_pov_simple(cp_name, blob_file, harness_name, sanitizer="AddressSanitizer"):
    cp_folder = os.path.join(os.getenv('AIXCC_CRS_SCRATCH_SPACE'), cp_name)

    # Change to the CP directory
    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        return False

    with tempfile.NamedTemporaryFile(delete=False) as temp_blob_file:
        shutil.copyfile(blob_file, temp_blob_file.name)
        temp_blob_file_path = temp_blob_file.name

    # First, build the CP
    if check_first_run():
        # print("[*] Let's build the cp for the first time.")
        subprocess.run(["./run.sh", "build"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # print(
    #     f"[*] Verifying with ./run.sh run_pov {temp_blob_file_path} {harness_name}")
    # Run the PoV with the temporary file
    pov_run = subprocess.run(
        ["./run.sh", "run_pov", temp_blob_file_path, harness_name], capture_output=True)

    pov_output = pov_run.stdout
    pov_error = pov_run.stderr
    san_msg = "Testing msg"

    # print(pov_output)
    # print(pov_error)

    if sanitizer.encode() in pov_error:
        print("\nSanitizer fired as expected.\n")
        # Extract fields like 'AddressSanitizer: global-buffer-overflow' from pov_error
        error_pattern = re.compile(
            r'==ERROR: (AddressSanitizer:\s*[^\s]+)\s*on ')
        sanitizer_errors = error_pattern.findall(pov_error.decode())

        if len(sanitizer_errors) > 0:
            # print("\nSanitizer errors found:")
            # for error in sanitizer_errors:
            san_msg = sanitizer_errors[0]

        with open(TMP_FILE_ASAN_LOG, "w") as log_file:
            log_file.write(san_msg)

        return True
    else:
        print("\nSanitizer did not fire.\n")
        return False


def main():
    parser = argparse.ArgumentParser(description="Verify PoV Simple")
    parser.add_argument("cp_name", type=str, help="The name of the CP")
    parser.add_argument("blob_file", type=str,
                        help="The path to the blob file")
    parser.add_argument("harness_name", type=str,
                        help="The name of the harness")
    parser.add_argument("--sanitizer", type=str, default="AddressSanitizer",
                        help="The sanitizer to use (default: AddressSanitizer)")

    args = parser.parse_args()

    result = verify_pov_simple(
        args.cp_name, args.blob_file, args.harness_name, args.sanitizer)
    if result:
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
