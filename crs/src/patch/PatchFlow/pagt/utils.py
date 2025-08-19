import hashlib
import multiprocessing
import os
import yaml
import shutil
import subprocess
import tempfile
from typing import Optional, Set, Union
from functools import wraps

from pagt.sanitizer import Sanitizer
from pagt.language import ProgLang

PROC_MANAGER = multiprocessing.Manager()


def get_n_proc() -> int:
    return int(os.getenv("AIXCC_PATCH_NPROC", 2))


def get_cp_path() -> str:
    cp_root = os.getenv("AIXCC_CP_ROOT", "/cp_root")
    if (cp_name := os.getenv("DEBUG_CP_NAME")) is not None:
        return os.path.join(cp_root, cp_name)

    for subdir in os.listdir(cp_root):
        if os.path.exists(os.path.join(cp_root, subdir, "project.yaml")):
            return os.path.join(cp_root, subdir)


def get_crs_scratch_space() -> str:
    return os.getenv("AIXCC_CRS_SCRATCH_SPACE", "/crs_scratch")


def run_once(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not wrapper.has_run:
            wrapper.has_run = True
            return f(*args, **kwargs)

    wrapper.has_run = False
    return wrapper


@run_once
def initialize_crs_scratch_space() -> None:
    crs_scratch = get_crs_scratch_space()

    ## Step 1: Initialize the scratch space for patch
    crs_scratch_patch = os.path.join(crs_scratch, "patch")
    local_crs_scratch_patch = "/app/crs_scratch/patch"

    shutil.rmtree(crs_scratch_patch, ignore_errors=True)
    shutil.copytree(local_crs_scratch_patch, crs_scratch_patch)

    ## Step 2: Initialize the scratch space for verifier
    crs_scratch_patch_verifier = os.path.join(crs_scratch_patch, "verifier")
    os.makedirs(crs_scratch_patch_verifier)

    crs_scratch_patch_verifier_slots = os.path.join(crs_scratch_patch, "verifier", "slots")
    os.makedirs(crs_scratch_patch_verifier_slots)
    for sanitizer in get_cp_sanitizers():
        os.makedirs(os.path.join(crs_scratch_patch_verifier_slots, sanitizer))
        for id in range(get_n_proc()):
            os.makedirs(os.path.join(crs_scratch_patch_verifier_slots, sanitizer, f"{id}"))

    crs_scratch_patch_verifier_cache = os.path.join(crs_scratch_patch, "verifier", "cache")
    os.makedirs(crs_scratch_patch_verifier_cache)

    ## Step 3: Initialize the scratch space for tmp
    crs_scratch_patch_tmp = os.path.join(crs_scratch_patch, "tmp")
    os.makedirs(crs_scratch_patch_tmp)

    ## Step 4: Initialize the scratch space for revising patch
    crs_scratch_patch_revised = os.path.join(crs_scratch_patch, "revised")
    shutil.copytree(get_cp_path(), crs_scratch_patch_revised)

    ## Step 5: Initialize the contexts space
    crs_scratch_patch_contexts = os.path.join(crs_scratch_patch, "contexts")
    os.makedirs(crs_scratch_patch_contexts)

    ## Step 6: Initialize the scratch space for LSP
    crs_scratch_patch_lsp = os.path.join(crs_scratch_patch, "lsp")
    os.makedirs(crs_scratch_patch_lsp)

    crs_scratch_patch_lsp_ctags = os.path.join(crs_scratch_patch_lsp, "ctags")
    crs_scratch_patch_lsp_clangd = os.path.join(crs_scratch_patch_lsp, "clangd")
    crs_scratch_patch_lsp_os = os.path.join(crs_scratch_patch_lsp, "os")
    shutil.copytree(get_cp_path(), crs_scratch_patch_lsp_ctags)
    shutil.copytree(get_cp_path(), crs_scratch_patch_lsp_clangd)
    shutil.copytree(get_cp_path(), crs_scratch_patch_lsp_os)

    crs_scratch_patch_lsp_bear = os.path.join(crs_scratch_patch_lsp, "bear")
    os_info = subprocess.getoutput(f"{crs_scratch_patch_lsp_os}/run.sh -x custom cat /etc/issue")

    folder_name = "default"
    if "Ubuntu" in os_info:
        for version in ["18", "20", "22", "24"]:
            if version in os_info:
                folder_name = f"Ubuntu_{version}_04"

    shutil.copytree(
        os.path.join(crs_scratch_patch, f"compiler/bear-collections/{folder_name}/Bear"),
        crs_scratch_patch_lsp_bear,
    )


def get_cp_yaml_config() -> dict:
    config_path = f"{get_cp_path()}/project.yaml"
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def get_cp_language() -> ProgLang:
    lang = get_cp_yaml_config()["language"].lower()
    if lang == "c":
        return ProgLang.C
    elif lang == "java":
        return ProgLang.JAVA
    else:
        raise ValueError(f"Unsupported language: {lang}")


def get_cp_name() -> str:
    return get_cp_yaml_config()["cp_name"]


def get_cp_source_path() -> str:
    return os.path.join(get_cp_path(), "src")


def is_linux_kernel() -> bool:
    config = get_cp_yaml_config()
    for _, sanitizer_string in config["sanitizers"].items():
        if "KASAN" in sanitizer_string:
            return True
    else:
        return False


def get_cp_sanitizers() -> Set[Sanitizer]:
    if get_cp_language() == ProgLang.JAVA:
        return set([Sanitizer.JazzerSanitizer, Sanitizer.AIxCC])

    assert get_cp_language() == ProgLang.C
    if is_linux_kernel():
        return set([Sanitizer.KernelAddressSanitizer, Sanitizer.AIxCC])
    else:
        return set([Sanitizer.AddressSanitizer, Sanitizer.MemorySanitizer, Sanitizer.UndefinedBehaviorSanitizer, Sanitizer.AIxCC])


def get_cp_docker_image() -> str:
    config = get_cp_yaml_config()
    return config["docker_image"]


def get_runpov_time_limit() -> int:
    return 600 if is_linux_kernel() else 30


def create_crs_scratch_tmp_file() -> str:
    crs_scratch_patch_tmp = os.path.join(get_crs_scratch_space(), "patch", "tmp")
    fd, path = tempfile.mkstemp(dir=crs_scratch_patch_tmp)
    os.close(fd)

    return path


def guess_source_relative_path(path_: str) -> Optional[str]:
    if not hasattr(guess_source_relative_path, "pathset"):
        guess_source_relative_path.pathset = []

        src_root = get_cp_source_path()
        for proj in get_cp_yaml_config()["cp_sources"]:
            for root, _, files in os.walk(os.path.join(src_root, proj)):
                for file in files:
                    new_path = os.path.relpath(os.path.join(root, file), src_root)
                    new_path_parts = new_path.split(os.sep)
                    new_path_parts.reverse()
                    guess_source_relative_path.pathset.append((new_path, new_path_parts))

    path = os.path.normpath(path_)

    path_parts = path.split(os.sep)
    path_parts.reverse()

    best_match = None
    best_len = 0

    for candidate, candidate_parts in guess_source_relative_path.pathset:
        common_len = 0
        for a, b in zip(candidate_parts, path_parts):
            if a != b:
                break
            common_len += 1

        if common_len > best_len:
            best_match = candidate
            best_len = common_len

    return best_match


def md5(data: Union[str, bytes]) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.md5(data).hexdigest()
