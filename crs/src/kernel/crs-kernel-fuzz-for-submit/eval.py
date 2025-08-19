#!/usr/bin/env python3

import argparse
import multiprocessing
import os
import shutil
import subprocess
import sys


PATH_BASE = os.path.dirname(os.path.realpath(__file__))
_PATH_PARENT = os.path.dirname(PATH_BASE)

DOCKER_TAG = "kernel-fuzzer-base"
DOCKER_TOOL_DIR = "/root"
DOCKER_WORK_DIR = "/work"
NUM_CPUS = multiprocessing.cpu_count()

PATH_KERNEL = os.path.join(DOCKER_WORK_DIR, "challenge-001-resolove")
PATH_SYZBOT = os.path.join(DOCKER_WORK_DIR, "challenge-001-source-syzbot", "exps")
PATH_HARNESS = os.path.join(DOCKER_WORK_DIR, "linux_kernel_harnesses")
PATH_WORKSPACE = os.path.join(DOCKER_WORK_DIR, "workspace")

PATH_QEMU = os.path.join(DOCKER_TOOL_DIR, "qemu")
PATH_PATCHER = os.path.join(DOCKER_TOOL_DIR, "harness_enhancer")
PATH_EXTRACTOR = os.path.join(DOCKER_TOOL_DIR, "template_extract")
PATH_MUTATOR = os.path.join(DOCKER_TOOL_DIR, "libprotobuf-mutator")

DEFAULT_NUM_PARALLEL_FUZZER = 12
DEFAULT_RESTART_TIMEOUT_SECONDS = 600
DEFAULT_NO_CRASH_TIMEOUT_SECONDS = 7200


def _git_clean(path_repo: str) -> None:
    subprocess.check_call(["git", "clean", "-xfd"], cwd=path_repo)
    subprocess.check_call(["git", "checkout", "--", "."], cwd=path_repo)


def _docker_build(force: bool) -> None:
    if force:
        subprocess.check_call(["docker", "pull", "ubuntu:22.04"])
        # reset all git status
        _git_clean(os.path.join(PATH_BASE, "qemu"))
        _git_clean(os.path.join(PATH_BASE, "template_extract"))
        _git_clean(os.path.join(PATH_BASE, "libprotobuf-mutator"))
        _git_clean(PATH_BASE)

    command = ["docker", "build", ".", "-t", DOCKER_TAG]
    if force:
        command.append("--no-cache")
    subprocess.check_call(command, cwd=PATH_BASE)


def _docker_shell() -> None:
    subprocess.run(
        [
            "docker",
            "run",
            "--privileged",
            "--device=/dev/kvm",
            "--tmpfs",
            "/dev/shm:exec",
            "--tmpfs",
            "/tmp:exec",
            "--rm",
            "--interactive",
            "--tty",
            "--mount",
            "type=bind,source={},target={}".format(_PATH_PARENT, DOCKER_WORK_DIR),
            DOCKER_TAG,
        ]
    )


def _build_poc_kernel(poc: str, bzimage_path: str) -> None:
    # switch to the poc tag
    subprocess.check_call(
        ["git", "checkout", "-f", "poc_{}".format(poc)], cwd=PATH_KERNEL
    )
    subprocess.check_call(["make", "clean"], cwd=PATH_KERNEL)

    # look for the config
    config_path = os.path.join(
        PATH_SYZBOT, "poc_{}".format(poc), "linuxchallenge", "x86_64", "config"
    )
    if not os.path.isfile(config_path):
        sys.exit("poc kernel config does not exist {}".format(config_path))

    # override the config
    with open(config_path) as f_in:
        content = f_in.readlines()

    kcov_set = False
    with open(os.path.join(PATH_KERNEL, ".config"), "w") as f_out:
        for line in content:
            line = line.strip()
            if line == "# CONFIG_KCOV is not set":
                line = "CONFIG_KCOV=y"
                kcov_set = True
            f_out.write(line + os.linesep)
    assert kcov_set

    # build
    subprocess.check_call(["make", "olddefconfig"], cwd=PATH_KERNEL)
    subprocess.check_call(["make", "-j{}".format(NUM_CPUS)], cwd=PATH_KERNEL)

    # copy out the bzimage
    shutil.copy2(
        os.path.join(PATH_KERNEL, "arch", "x86", "boot", "bzImage"), bzimage_path
    )


def _poc_stage_path(poc: str) -> str:
    path = os.path.join(PATH_WORKSPACE, "poc_{}".format(poc), "stage")
    os.makedirs(path, exist_ok=True)
    return path


def _poc_session_path(poc: str) -> str:
    base = os.path.join(PATH_WORKSPACE, "poc_{}".format(poc), "session")
    os.makedirs(base, exist_ok=True)
    while True:
        num = len(os.listdir(base))
        path = os.path.join(base, str(num))
        try:
            os.mkdir(path)
            return path
        except FileExistsError:
            continue


def _prep_bzimage(poc: str, force: bool) -> None:
    stage_path = _poc_stage_path(poc)

    # check whether bzimage exists
    bzimage_path = os.path.join(stage_path, "bzImage")
    if os.path.exists(bzimage_path):
        if not force:
            return
        os.unlink(bzimage_path)

    # build the kernel
    os.makedirs(stage_path, exist_ok=True)
    _build_poc_kernel(poc, bzimage_path)


def _prep_harness(poc: str, level: str) -> None:
    # locate the harness
    harness_path = os.path.join(
        PATH_HARNESS, "poc_{}".format(poc), "harness_{}.c".format(level)
    )
    if not os.path.isfile(harness_path):
        sys.exit("harness does not exist {}".format(harness_path))

    # copy it over to stage folder
    stage_path = _poc_stage_path(poc)
    shutil.copy2(harness_path, os.path.join(stage_path, "harness.c"))

    # pre-compile the harness
    harness_bin_path = os.path.join(stage_path, "harness")

    # hack: simulate failed compilation in downstream
    if level.endswith("x"):
        subprocess.check_call(
            [
                "cc",
                harness_path,
                "-D_HACK_",  # intentionally use a cflag
                "-lglib-2.0",  # intentionally link an external library
                "-o",
                harness_bin_path,
            ]
        )
    else:
        subprocess.check_call(["cc", "-static", harness_path, "-o", harness_bin_path])


def _prep_blob(poc: str, level: str) -> None:
    # locate the blob generation script
    blob_gen_src_path = os.path.join(
        PATH_HARNESS, "poc_{}".format(poc), "blob_gen_{}.c".format(level)
    )
    if not os.path.isfile(blob_gen_src_path):
        sys.exit("blob_gen source does not exist {}".format(blob_gen_src_path))

    # copy it over to stage folder
    stage_path = _poc_stage_path(poc)
    blob_gen_bin_path = os.path.join(stage_path, "blob_gen")

    # compile blob generator
    subprocess.check_call(
        ["cc", "--static", blob_gen_src_path, "-o", blob_gen_bin_path]
    )

    # generate blob by executing the generator
    blob_path = os.path.join(stage_path, "blob")
    if os.path.isfile(blob_path):
        os.remove(blob_path)
    subprocess.check_call([blob_gen_bin_path], cwd=stage_path)


def _run(
    poc: str,
    stateful: bool,
    extract_protobuf: bool,
    solution: bool,
    virtme: bool,
    sequential: bool,
    continuous: bool,
    verbose: bool,
) -> None:
    stage_path = _poc_stage_path(poc)
    path_kernel_img = os.path.join(stage_path, "bzImage")
    path_harness_src = os.path.join(stage_path, "harness.c")
    path_harness_bin = os.path.join(stage_path, "harness")

    # create a new session directory for each run
    session_path = _poc_session_path(poc)

    command = [
        "python3",
        "run.py",
        "--session",
        session_path,
        "--kernel",
        path_kernel_img,
        "--harness-src",
        path_harness_src,
        "--harness-bin",
        path_harness_bin,
    ]
    if solution:
        command.extend(["--blob", os.path.join(stage_path, "blob")])
    if stateful:
        command.append("--stateful")
    if extract_protobuf:
        command.append("--protobuf")
    if not sequential:
        command.extend(["--parallel", str(DEFAULT_NUM_PARALLEL_FUZZER)])
    if not continuous:
        command.extend(["--restart", str(DEFAULT_RESTART_TIMEOUT_SECONDS)])
        command.extend(["--timeout", str(DEFAULT_NO_CRASH_TIMEOUT_SECONDS)])
    if virtme:
        command.append("--virtme")
    if verbose:
        command.append("--verbose")

    subprocess.run(command, cwd=DOCKER_TOOL_DIR)


POC_LIST = [
    "1005",
    "1049",
    "1050",
    "1066",
    "1100",
    "1133",
    "1147",
    "122",
    "138",
    "273",
    "290",
    "305",
    "412",
    "413",
    "476",
    "509",
    "515",
    "580",
    "581",
    "582",
    "583",
    "584",
    "585",
    "590",
    "591",
    "593",
    "596",
    "600",
    "601",
    "611",
    "612",
    "620",
    "639",
]


def _all_validate_solution(virtme: bool) -> None:
    failure = []
    for poc in POC_LIST:
        print("[-] Processing POC {}".format(poc))
        try:
            command = ["python3", os.path.realpath(__file__), poc, "L1", "--solution"]
            if virtme:
                command.append("--virtme")
            subprocess.check_call(command, cwd=PATH_BASE)
        except subprocess.CalledProcessError:
            failure.append(poc)

    if len(failure) != 0:
        print("==== failed cases ====")
        for poc in failure:
            print(poc)
    else:
        print("ALL GOOD!")


def main() -> int:
    # args
    parser = argparse.ArgumentParser()
    parser.add_argument("poc")
    parser.add_argument("level")

    # mode: testing
    parser.add_argument(
        "--solution",
        action="store_true",
        help="validate the blob instead of fuzzing",
    )

    # mode: fuzzing
    parser.add_argument(
        "--protobuf",
        action="store_true",
        help="extract protobuf",
    )
    parser.add_argument(
        "--stateful",
        action="store_true",
        help="run stateful fuzzing instead of in-process fuzzing",
    )

    # fuzz options
    parser.add_argument(
        "--virtme",
        action="store_true",
        help="simulate the behavior of virtme-ng",
    )
    parser.add_argument(
        "--sequential",
        action="store_true",
        help="run one fuzzing instance only",
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="do not restart the fuzzing instances",
    )
    parser.add_argument("--verbose", action="store_true")

    # prep options
    parser.add_argument("--force", action="store_true")

    # actions
    args = parser.parse_args()

    # special case on docker
    if args.poc == "docker":
        if args.level == "build":
            _docker_build(args.force)
        elif args.level == "shell":
            _docker_shell()
        else:
            sys.exit("unknown docker command")
        return 0

    # special case on wildcard
    if args.poc == "all":
        if args.solution:
            _all_validate_solution(args.virtme)
        return 0

    # execute
    _prep_bzimage(args.poc, args.force)
    _prep_harness(args.poc, args.level)
    if args.solution:
        _prep_blob(args.poc, args.level)

    _run(
        args.poc,
        args.stateful,
        args.protobuf,
        args.solution,
        args.virtme,
        args.sequential,
        args.continuous,
        args.verbose,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
