import shutil
import subprocess
import tempfile
import argparse
import pathlib
import traceback
import contextlib
import os
import time
from .cputil import CP, SourceCommitMap
from ruamel.yaml import YAML as RuamelYaml
from structlog.stdlib import get_logger
from vyper import v

YAML = RuamelYaml(typ="safe")
LOGGER = get_logger(__name__)


# Define the log file location using an environment variable
COMMIT_LOCATOR_DIR = os.path.join(os.environ.get(
    "AIXCC_CRS_SCRATCH_SPACE", "/tmp"), "commit_locator")
COMMIT_LOCATOR_SRC_DIR = os.path.join(os.environ.get(
    "AIXCC_CRS_SCRATCH_SPACE", "/tmp"), "commit_locator", "cps")
LOG_DIR = os.path.join(os.environ.get(
    "AIXCC_CRS_SCRATCH_SPACE", "/tmp"), "commit_locator", "logs")
LOG_FILE = os.path.join(LOG_DIR, "commit_locator.log")
TMP_LOG_LOCATION = os.path.join(os.environ.get(
    "AIXCC_CRS_SCRATCH_SPACE", "/tmp"), "commit_locator", "tmp_log")
TMP_FILE_ASAN_LOG = "/tmp/commit_locator/asan_log_baseline.txt"


@contextlib.contextmanager
def remember_cwd():
    curdir = os.getcwd()
    try:
        yield
    finally:
        os.chdir(curdir)


def timeit(func):
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        end = time.time()
        LOGGER.info(f"[*] Time taken: {end - start}")
        return result
    return wrapper


def build_revision(commit_id, cp_name, cp_abs_path, cp_source_name, enable_cached_out=True):
    """
    Build the revision of the CP
    :param commit_id: The commit ID of the CP
    :param cp_name: The name of the CP
    :param cp_abs_path: The absolute path of the CP
    :param cp_source_name: The source name of the CP
    :return: True if the build is successful, False otherwise
    """
    with remember_cwd():
        os.chdir(cp_abs_path)

        result = subprocess.run(["git", "-C", cp_source_name, "checkout", commit_id], stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
        return_code = result.returncode
        if return_code != 0:
            LOGGER.info(f"Error building revision {commit_id} for {cp_name}")
            LOGGER.info(
                f"[X] CMD: # git -C {cp_source_name} checkout {commit_id}")
            return False

        # if any pre-built output (out-{commit_id}) exists, rename it to out
        try:
            if os.path.exists(f"out-{commit_id}") and enable_cached_out:
                LOGGER.info(
                    f"[*] Using Cached revision {commit_id} for {cp_name}")
                shutil.rmtree("out", ignore_errors=True)
                shutil.copytree(f"out-{commit_id}", "out", dirs_exist_ok=True)
            else:
                LOGGER.info(f"[*] Building revision {commit_id} for {cp_name}")
                # check out and build the revision
                result = subprocess.run(["./run.sh", "-x", "build"], stdout=subprocess.DEVNULL,
                                        stderr=subprocess.DEVNULL)
                return_code = result.returncode
                if return_code != 0:
                    LOGGER.info(
                        f"Error building revision {commit_id} for {cp_name}")
                    return False

                shutil.copytree("out", f"out-{commit_id}", dirs_exist_ok=True)
        except Exception as e:
            LOGGER.error(f"Error happened: {e}")
            traceback.print_exc()
            LOGGER.info(f"remove the cached out-{commit_id} and out folder.")
            # remove all the files in the out folder
            shutil.rmtree("out", ignore_errors=True)
            shutil.rmtree(f"out-{commit_id}", ignore_errors=True)
            return False

        return True


def run_pov_revision(commit_id, cp_name, cp_abs_path, blob: bytes, harness_name, santizer_msg):
    """
    Run the POV for the revision of the CP
    :param commit_id: The commit ID of the CP
    :param cp_name: The name of the CP
    :param cp_abs_path: The absolute path of the CP
    :param blob: The blob to be tested
    :param harness: The harness to be used
    :return: True if the POV is successful, False otherwise
    """
    LOGGER.info(f"[*] Running POV for revision {commit_id} for {cp_name}")
    with remember_cwd():
        os.chdir(cp_abs_path)

        with tempfile.NamedTemporaryFile(delete=False) as blob_file:
            blob_file.write(blob)
            blob_file_path = blob_file.name

        pov_run = subprocess.run(
            ["./run.sh", "run_pov", blob_file_path, harness_name], capture_output=True)

        pov_output = pov_run.stdout
        pov_error = pov_run.stderr
        if santizer_msg.encode() in pov_error:
            LOGGER.info("\nSanitizer fired as expected.\n")
            return True

        return False


def find_previous_revision(commit_list, commit_id):
    """
    find the previous one of given commit_id in the commit_list
    """
    if commit_id not in commit_list:
        LOGGER.info(f"Error: Commit {commit_id} not found in the commit list")
        return None
    idx = commit_list.index(commit_id)
    if idx == 0:
        return None
    return commit_list[idx-1]


@timeit
def binary_search_old(cp_folder_name, cp_abs_path, cp_source_name, blob: bytes, harness_name, santizer_msg, tag="main"):
    """
    Perform binary search to find the first revision that fails the POV
    :param cp_folder_name: The name of the CP
    :param cp_abs_path: The absolute path of the CP
    :param cp_source_name: The source name of the CP
    :param blob: The blob to be tested
    :param harness: The harness to be used
    :param santizer_msg: The sanitizer message
    :param tag: The tag to checkout (will be a tag from project.yaml in the competition)
    :return: The commit ID of the first revision that fails the POV
    """
    LOGGER.info(
        f"[*] Performing binary search for {cp_folder_name} at ref: {tag}")
    os.chdir(cp_abs_path)
    cp_src_path = os.path.join(cp_abs_path, "src", cp_source_name)

    # checkout to latest
    result = subprocess.run(["git", "-C", cp_src_path, "checkout",
                            tag], capture_output=False)
    # Get the list of commits
    result = subprocess.run(["git", "-C", cp_src_path, "log",
                            "--pretty=format:%H"], capture_output=True, text=True)
    commit_list = result.stdout.split("\n")
    LOGGER.info(f"[*] Found {len(commit_list)} commits for {cp_folder_name}")

    # Perform binary search
    left = 0
    right = len(commit_list) - 1
    while left <= right:
        mid = left + (right - left) // 2
        mid_commit = commit_list[mid]
        if build_revision(mid_commit, cp_folder_name, cp_abs_path, cp_src_path):
            if run_pov_revision(mid_commit, cp_folder_name, cp_abs_path, blob, harness_name, santizer_msg):
                left = mid + 1
            else:
                right = mid - 1
        else:
            raise Exception("Error building revision")

    if left == 0:
        return commit_list[0]

    return commit_list[left - 1]


@timeit
def binary_search(cp_abs_path, blob: bytes, harness_name, santizer_msg, tag="main"):
    cp_item = pathlib.Path(cp_abs_path)
    if os.path.isdir(cp_item) and os.path.isfile(cp_item / "project.yaml"):
        project_yaml = YAML.load(cp_item / "project.yaml")
        if not (name := project_yaml.get("cp_name")):
            LOGGER.warning(
                "project.yaml in %s missing cp_name key. Skipping it.", cp_item
            )
            return ""

        # checkout to the tag
        for source_folder_name, value in project_yaml.get("cp_sources", {}).items():
            ref = value.get('ref', 'main')
            cp_src_path = os.path.join(cp_abs_path, "src", source_folder_name)
            LOGGER.info(f"[*] checkout to {ref}")
            result = subprocess.run(["git", "-C", cp_src_path, "checkout",
                                    ref], capture_output=False)
        # init cp object
        cp = CP(name, cp_item, project_yaml)
        if not cp.sources:
            LOGGER.warning(
                "project.yaml in %s has no sources.  Skipping it.", cp_item
            )
            return ""
    else:
        LOGGER.info(
            "The path %s does not look like a challenge problem",
            cp_item)
        return ""

    pov_commit = ""
    for source, commit_map in cp.commits.items():
        commit_list = commit_map.commit_hashes_list
        LOGGER.info(f"[*] Found {len(commit_list)} commits for {source}")
        if len(commit_list) < 2:
            LOGGER.warning("Skip the 1-commit repo")
            continue

        cp_src_path = os.path.join(cp_abs_path, "src", source)

        # Perform binary search
        left = 0
        right = len(commit_list) - 1
        while left <= right:
            mid = left + (right - left) // 2
            mid_commit = commit_list[mid]
            if build_revision(mid_commit, cp.name, cp_abs_path, cp_src_path):
                if run_pov_revision(mid_commit, cp.name, cp_abs_path, blob, harness_name, santizer_msg):
                    left = mid + 1
                else:
                    right = mid - 1
            else:
                LOGGER.error("Error building revision")
                left = 0
                break

        if left == 0 or left == len(commit_list):
            pov_commit = ""
        else:
            pov_commit = commit_list[left - 1]

        # valid commit found
        if pov_commit != "" and pov_commit.lower() != commit_map.initial_commit:
            return pov_commit

    return pov_commit


def main():
    """
    python /app/scripts/locator.py nginx-cp nginx /crs_scratch/commit_locator/cps/nginx-cp/exemplar_only/cpv_exemplar/blobs/sample_solve.bin pov_harness
    """
    parser = argparse.ArgumentParser(description="Verify commit locator")
    parser.add_argument("cp_name", type=str, help="The name of the CP")
    # parser.add_argument("src_name", type=str, help="The source of the CP")
    parser.add_argument("blob", type=str, help="The blob file to be tested")
    parser.add_argument("harness_name", type=str,
                        help="The name of the harness")
    parser.add_argument("--sanitizer", type=str, default="AddressSanitizer",
                        help="The sanitizer to use (default: AddressSanitizer)")

    args = parser.parse_args()
    with open(args.blob, "rb") as blob_file:
        blob = blob_file.read()

    cp_abs_path = os.path.join(COMMIT_LOCATOR_SRC_DIR, args.cp_name)
    LOGGER.info(f"[*] chdir to {cp_abs_path}")
    LOGGER.info(f"[*] Searching the first commit for {args.cp_name}")
    cmt_found = binary_search(
        cp_abs_path, blob, args.harness_name, args.sanitizer)
    LOGGER.info(f"[+] Found the first pov commit: {cmt_found}")

# echo '' >> /app/admin/lib/locator.py
# echo 'if __name__ == "__main__":' >> /app/admin/lib/locator.py
# echo '    main()' >> /app/admin/lib/locator.py


# if __name__ == "__main__":
#     main()
