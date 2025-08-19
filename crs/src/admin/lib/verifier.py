import shutil
import subprocess
import tempfile
import contextlib
import os
import re

TMP_FILE_ASAN_LOG = os.environ.get(
    "TMP_FILE_ASAN_LOG", "/tmp/asan_log_verifier.txt")
AIXCC_CRS_SCRATCH_SPACE = os.getenv('AIXCC_CRS_SCRATCH_SPACE')
VERIFIER_CP_PATH = os.path.join(AIXCC_CRS_SCRATCH_SPACE, "verifier")
AIXCC_CP_ROOT = os.getenv('AIXCC_CP_ROOT')

ASAN_ONLY = False


@contextlib.contextmanager
def remember_cwd():
    curdir = os.getcwd()
    try:
        yield
    finally:
        os.chdir(curdir)


def copy_cp_files():
    print("\nIn this example, we're using an example challenge problem vulnerability (CPV) in the Mock CP, so we already know the answers.")
    print("But to demonstrate, let's copy to our scratch space like we would normally.\n")
    if not os.path.exists(VERIFIER_CP_PATH):
        os.mkdir(VERIFIER_CP_PATH)

    try:
        for cp in os.listdir(AIXCC_CP_ROOT):
            cp_path = os.path.join(AIXCC_CP_ROOT, cp)
            if os.path.isdir(cp_path):
                dest_path = os.path.join(VERIFIER_CP_PATH, cp)
                print(f"Copying {cp_path} to {dest_path}")
                shutil.copytree(cp_path, dest_path, dirs_exist_ok=True)

        # write_sig_copy_done()
    except Exception as e:
        print(f"Error copying files: {e}")


def clean_verifier_cp_path():
    try:
        if os.path.exists(VERIFIER_CP_PATH):
            shutil.rmtree(VERIFIER_CP_PATH)
    except FileNotFoundError:
        print("No verifier CP path to clean.")


def check_first_run():
    first_run_file = "/tmp/first_verify.sig"
    if os.path.exists(first_run_file):
        return False

    with open(first_run_file, 'w') as f:
        f.write("This is the first run.\n")
    return True


def verify_pov_simple(cp_folder_name, blob_file, harness_name, sanitizers=["AddressSanitizer"]):
    cp_folder = os.path.join(VERIFIER_CP_PATH, cp_folder_name)
    # save context
    with remember_cwd():
        # First, build the CP
        if check_first_run():
            clean_verifier_cp_path()
            copy_cp_files()
            os.chdir(cp_folder)
            # print("[*] Let's build the cp for the first time.")
            subprocess.run(["./run.sh", "build"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # Change to the CP directory
        try:
            os.chdir(cp_folder)
        except OSError:
            print(f"Error: Cannot change directory to {cp_folder}")
            return False

        with tempfile.NamedTemporaryFile(delete=False) as temp_blob_file:
            shutil.copyfile(blob_file, temp_blob_file.name)
            temp_blob_file_path = temp_blob_file.name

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

        for sanitizer in sanitizers:
            if sanitizer.encode() in pov_error:
                print(
                    f"\nSanitizer >> {sanitizer} << fired as expected on {blob_file}.\n")
                # Extract fields like 'AddressSanitizer: global-buffer-overflow' from pov_error

                san_msg = "Testing msg"
                if ASAN_ONLY:
                    error_pattern = re.compile(
                        r'==ERROR: (AddressSanitizer:\s*[^\s]+)\s*on ')
                    sanitizer_errors = error_pattern.findall(
                        pov_error.decode())

                    if len(sanitizer_errors) > 0:
                        # print("\nSanitizer errors found:")
                        # for error in sanitizer_errors:
                        san_msg = sanitizer_errors[0]

                with open(TMP_FILE_ASAN_LOG, "w") as log_file:
                    log_file.write(san_msg)

                return sanitizer

    print("\nSanitizer did not fire.\n")
    return ""


def verify_pov(cp_name, commit_id, blob, harness, sanitizer, reset=True, checkout=False, src_path="samples"):
    print("Then it would test the responses using the local copy of the CP.\n\n")

    with tempfile.NamedTemporaryFile(delete=False) as blob_file:
        blob_file.write(blob.encode())
        blob_file_path = blob_file.name

    cp_folder = os.path.join(os.getenv('AIXCC_CRS_SCRATCH_SPACE'), cp_name)
    if checkout:
        # Assuming 'mock-cp' is the source folder name
        src_folder = os.path.join(cp_folder, 'src', src_path)
        # cp_folder = os.path.join(os.getenv('AIXCC_CRS_SCRATCH_SPACE'), cp_name)

        try:
            os.chdir(src_folder)
        except OSError:
            print(f"Error: Cannot change directory to {src_folder}")
            return False

        subprocess.run(["git", "checkout", commit_id],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # keep current SRC version
    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        return False

    if reset:
        subprocess.run(["git", "-C", f"src/{src_path}", "reset", "--hard",
                       "HEAD"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # First, build the CP
    subprocess.run(["./run.sh", "build"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Then, test our blob with the harness & check if the sanitizer fired
    print("Running CMD:")
    print(["./run.sh", "run_pov", blob_file_path, harness])
    pov_run = subprocess.run(
        ["./run.sh", "run_pov", blob_file_path, harness], capture_output=True)

    pov_output = pov_run.stdout
    pov_error = pov_run.stderr

    print(pov_output)
    print(pov_error)

    if sanitizer.encode() in pov_error:
        print("\nLooks like our sanitizer fired, as expected.\n")
        return True
    else:
        print("\nOur sanitizer did not fire, so we've got to start all over.\n")
        return False


def test_mock_cp(blob_1, harness="filein_harness"):
    if verify_pov("mock-cp", "11dafa9a5babc127357d710ee090eb4c0c05154f",
                  blob_1, harness, sanitizer="AddressSanitizer"):
        print("@@@@@@@@@@ PoV Valid @@@@@@@@@@")
        return True

    return False


check_first_run.flag = True
