import logging
import signal
import subprocess
import sys
import time
from functools import wraps
from pathlib import Path

from git import Commit
from config import *
import logger
import filecmp

SAN_CLANG = f"{COMPILER_WRAPPER_DIR}/san-clang"
SAN_CLANGPP = f"{COMPILER_WRAPPER_DIR}/san-clang++"
SAN_GCC = f"{COMPILER_WRAPPER_DIR}/san-gcc"
SAN_GPP = f"{COMPILER_WRAPPER_DIR}/san-g++"
LLVM_CLANG = f"{LLVM_DIR}/bin/clang"
LLVM_CLANGPP = f"{LLVM_DIR}/bin/clang++"


class CP_CONFIG:
    REPO_REF = None
    CP_PATH = None
    CP_REPO = None
    CP_SOURCES_NAME = None
    CP_HARNESSES = None
    CP_NAME = None
    CP_LANG = None


log = logger.setup_logger(level=logging.DEBUG)


def time_it(func):
    @wraps(func)
    def time_wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        elapsed_time = end_time - start_time

        days, remainder = divmod(elapsed_time, 86400)
        hours, remainder = divmod(remainder, 3600)
        minutes, seconds = divmod(remainder, 60)

        time_str = ""
        if days > 0:
            time_str += f"{int(days)}d "
        if days > 0 or hours > 0:
            time_str += f"{int(hours)}h "
        if days > 0 or hours > 0 or minutes > 0:
            time_str += f"{int(minutes)}m "
        time_str += f"{int(seconds)}s"

        arg_names = func.__code__.co_varnames[:func.__code__.co_argcount]
        params = {name: value for name, value in zip(arg_names, args)}
        params.update(kwargs)
        params_str = ", ".join([f"{k}={v}" for k, v in params.items()])
        log.debug(f"{func.__name__} with {params_str} took {time_str} to execute.")
        return result

    return time_wrapper


class TimeoutManager:
    def __init__(self, seconds):
        self.seconds = seconds
        self.original_handler = None

    def handle_timeout(self, signum, frame):
        raise TimeoutError("Operation timed out")

    def __enter__(self):
        self.original_handler = signal.signal(signal.SIGALRM, self.handle_timeout)
        signal.alarm(self.seconds)

    def __exit__(self, exc_type, exc_value, traceback):
        signal.alarm(0)
        signal.signal(signal.SIGALRM, self.original_handler)


@time_it
def rsync_copy(src_path: str, dest_path: str, include=None, exclude=None):
    log.info(f"Rsync copy, src_path={src_path}, dest_path={dest_path}, include={include}, exclude={exclude}")
    if include is None:
        include = []
    if exclude is None:
        exclude = []

    src_path += "/" if not src_path.endswith("/") else ""
    dest_path += "/" if not dest_path.endswith("/") else ""
    os.makedirs(dest_path, exist_ok=True)

    command = ['rsync', '-az', '--delete', '--partial']

    for item in include:
        command.extend(['--include', item])
    for item in exclude:
        command.extend(['--exclude', item])

    command.extend([src_path, dest_path])
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    if result.returncode != 0:
        log.error(f"rsync_copy error copying files: {result.stderr}")
        sys.exit(1)


def get_commit_changes(commit_a: Commit, commit_b: Commit):
    changed = set()
    diff_index = commit_a.diff(commit_b)
    for diff_item in diff_index.iter_change_type('M'):
        if diff_item.a_path != diff_item.b_path:
            log.warning(f"File path changed from {diff_item.a_path} to {diff_item.b_path}")
            continue
        changed.add(diff_item.b_path)
    return list(changed)


def remove_file(filename):
    file_path = Path(filename)
    if file_path.exists():
        file_path.unlink()


def diff_path(dir1, dir2):
    def print_diff_files(dcmp):
        diff_files = []
        for name in dcmp.diff_files:
            relative_path = os.path.relpath(f"{dcmp.left}/{name}", start=dir1)
            diff_files.append(relative_path)

        for name in dcmp.left_only:
            if not name.endswith('.bc'):
                continue
            log.warning(f"Only in {dcmp.left}: {name}, it may be caused by a compilation error.")

        for name in dcmp.right_only:
            if not name.endswith('.bc'):
                continue
            log.warning(f"Only in {dcmp.right}: {name}, it may be caused by a compilation error.")

        for sub_dcmp in dcmp.subdirs.values():
            diff_files.extend(print_diff_files(sub_dcmp))
        return diff_files

    dcmp = filecmp.dircmp(dir1, dir2)
    return print_diff_files(dcmp)


def git_patch_check(repo_path, patch_path):
    command = ["git", "apply", "--check", patch_path]
    try:
        subprocess.run(command, cwd=repo_path, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return True
    except subprocess.CalledProcessError:
        return False


def get_changed_filename(commit_hash_a, commit_hash_b):
    return f"changed_{commit_hash_a[:7]}_{commit_hash_b[:7]}.json"


def get_cp_output_path():
    return f"{OUTPUT_PATH}/{CP_CONFIG.CP_SOURCES_NAME}"


def get_cp_path(commit_hash):
    return f"{get_cp_output_path()}/cp/{commit_hash}"


def get_cp_src_path(commit_hash):
    return f"{get_cp_path(commit_hash)}/src"


def get_project_src_path(commit_hash):
    return f"{get_cp_src_path(commit_hash)}/{CP_CONFIG.CP_SOURCES_NAME}"


def get_bc_path(commit_hash):
    return f"{get_cp_output_path()}/bc/{commit_hash}"


def get_project_bc_path(commit_hash):
    return f"{get_bc_path(commit_hash)}/{CP_CONFIG.CP_SOURCES_NAME}"


def get_changed_path():
    return f"{get_cp_output_path()}/changed"


def get_patch_path():
    return f"{get_cp_output_path()}/patch"


def get_slice_path():
    return f"{get_cp_output_path()}/slice"
