#!/usr/bin/env python3

import argparse
import os
import shutil
import subprocess
import sys
from typing import Optional

PATH_BASE = os.path.dirname(os.path.realpath(__file__))

PATH_QEMU = os.path.join(PATH_BASE, "qemu")
PATH_PATCHER = os.path.join(PATH_BASE, "harness_enhancer")
PATH_EXTRACTOR = os.path.join(PATH_BASE, "template_extract")
PATH_MUTATOR = os.path.join(PATH_BASE, "libprotobuf-mutator")


def _run(
    path_session: str,
    path_kernel_img: str,
    path_harness_src: str,
    path_harness_bin: Optional[str],
    path_input_blob: Optional[str],
    is_stateful_fuzz: bool,
    extract_protobuf: bool,
    num_parallel_fuzzer: Optional[int],
    restart_per_seconds: Optional[int],
    exit_if_no_crash_in_seconds: Optional[int],
    simulate_virtme: bool,
    verbose: bool,
) -> None:
    os.makedirs(path_session, exist_ok=True)

    # check if this is validation only
    if path_input_blob is not None:
        # compile the harness first if not available
        if path_harness_bin is None:
            path_harness_bin = os.path.join(path_session, "harness")
            subprocess.check_call(
                [
                    "cc",
                    "-static",
                    "-o",
                    path_harness_bin,
                    path_harness_src,
                ],
                cwd=path_session,
            )

        # run the harness with the given blob
        command = [
            "python3",
            "eval.py",
            "linux",
            "check",
            "--kernel",
            path_kernel_img,
            "--harness",
            path_harness_bin,
            "--blob",
            path_input_blob,
        ]
        if simulate_virtme:
            command.append("--virtme")
        subprocess.check_call(command, cwd=PATH_QEMU)
        return

    # generic fuzzing routine
    path_fuzz_wks = os.path.join(path_session, "fuzz")
    os.makedirs(path_fuzz_wks, exist_ok=True)

    if extract_protobuf:
        # generate protobuf
        shutil.copy2(
            path_harness_src, os.path.join(PATH_EXTRACTOR, "harness", "harness.c")
        )
        # Fail-safe for the case where the protobuf extraction fails
        try:
            subprocess.check_call(["./run_trace_gen.sh", "harness"], cwd=PATH_EXTRACTOR)
        except:
            print("protobuf extraction failed")

        path_protobuf = os.path.join(PATH_EXTRACTOR, "out", "merged.proto")
        if not os.path.isfile(path_protobuf):
            # fail-safe for the case where the protobuf is not generated
            print("merged protobuf not generated")
            path_protobuf = os.path.join(PATH_MUTATOR, "aixcc", "fuzzinput.proto")

        # save a generated copy of protobuf to session
        shutil.copy2(path_protobuf, os.path.join(path_session, "merged.proto"))

        # build protobuf mutator
        path_protobuf_libfuzzer = os.path.join(path_session, "libaixcc.a")
        try:
            subprocess.check_call(
                [
                    "python3",
                    "link.py",
                    "--protobuf",
                    path_protobuf,
                    "--output",
                    path_protobuf_libfuzzer,
                ],
                cwd=PATH_MUTATOR,
            )
        except:
            print("protobuf mutator build failed")
            path_protobuf_libfuzzer = os.path.join(PATH_BASE, "libaixcc.a")
    else:
        path_protobuf_libfuzzer = None

    # fuzzing mode: stateful
    if is_stateful_fuzz:
        command = [
            "python3",
            "eval.py",
            "linux",
            "fuzz",
            "--kernel",
            path_kernel_img,
            "--harness",
            path_harness_src,
            "--stateful",
            "--workspace",
            path_fuzz_wks,
        ]
        if path_protobuf_libfuzzer is not None:
            command.extend(["--libfuzzer", path_protobuf_libfuzzer])
        if num_parallel_fuzzer is not None:
            command.extend(["--parallel", str(num_parallel_fuzzer)])
        if restart_per_seconds is not None:
            command.extend(["--restart", str(restart_per_seconds)])
        if exit_if_no_crash_in_seconds is not None:
            command.extend(["--timeout", str(exit_if_no_crash_in_seconds)])
        if simulate_virtme:
            command.append("--virtme")
        if verbose:
            command.append("--verbose")
        subprocess.check_call(command, cwd=PATH_QEMU)
        return

    # fuzzing mode: in-process
    path_harness_patched = os.path.join(path_session, "harness")
    command = [
        "python3",
        "patch.py",
        "--output",
        path_harness_patched,
        "--harness-src",
        path_harness_src,
    ]
    if path_harness_bin is not None:
        command.extend(["--harness-bin", path_harness_bin])
    if path_protobuf_libfuzzer is not None:
        command.extend(["--libfuzzer", path_protobuf_libfuzzer])

    # fail-safe logic when harness patching fails
    try:
        subprocess.check_call(command, cwd=PATH_PATCHER)
    except:
        print("harness patch failed")

    if not os.path.exists(path_harness_patched):
        if path_harness_bin is None:
            path_harness_patched = path_harness_src
        else:
            path_harness_patched = path_harness_bin

    # check if we are in dlsym mode, if so, force virtme simulation
    path_harness_so = path_harness_patched + ".so"
    if os.path.exists(path_harness_so):
        simulate_virtme = True

    # launch QEMU
    command = [
        "python3",
        "eval.py",
        "linux",
        "fuzz",
        "--kernel",
        path_kernel_img,
        "--harness",
        path_harness_patched,
        "--workspace",
        path_fuzz_wks,
    ]
    if num_parallel_fuzzer is not None:
        command.extend(["--parallel", str(num_parallel_fuzzer)])
    if restart_per_seconds is not None:
        command.extend(["--restart", str(restart_per_seconds)])
    if exit_if_no_crash_in_seconds is not None:
        command.extend(["--timeout", str(exit_if_no_crash_in_seconds)])
    if simulate_virtme:
        command.append("--virtme")
    if verbose:
        command.append("--verbose")
    subprocess.check_call(command, cwd=PATH_QEMU)


def main() -> int:
    # args
    parser = argparse.ArgumentParser()

    # arg: session
    parser.add_argument(
        "--session",
        required=True,
        help="path to the current execution session",
    )

    # arg: challenge
    parser.add_argument(
        "--kernel",
        required=True,
        help="path to kernel bzImage",
    )
    parser.add_argument(
        "--harness-src",
        required=True,
        help="path to harness source file",
    )
    parser.add_argument(
        "--harness-bin",
        help="path to harness binary file",
    )
    parser.add_argument(
        "--blob",
        help="path to blob file, setting this will enter validation mode",
    )

    # arg: fuzzing modes
    parser.add_argument(
        "--stateful",
        action="store_true",
        help="run stateful fuzzing instead of in-process fuzzing",
    )
    parser.add_argument(
        "--protobuf",
        action="store_true",
        help="extract protobuf from harness instead of using the default mutator",
    )

    # arg: fuzzing configs
    parser.add_argument(
        "--parallel",
        type=int,
        help="number of concurrent fuzzing instances",
    )
    parser.add_argument(
        "--restart",
        type=int,
        help="timeout and restart after the specific duration (in seconds)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        help="exit fuzzing task if not crash found within the specific duration (in seconds)",
    )

    # args: other options
    parser.add_argument(
        "--virtme",
        action="store_true",
        help="simulate the effects of virtme-ng",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="verbose logging and message printing",
    )

    # actions
    args = parser.parse_args()
    _run(
        args.session,
        args.kernel,
        args.harness_src,
        args.harness_bin,
        args.blob,
        args.stateful,
        args.protobuf,
        args.parallel,
        args.restart,
        args.timeout,
        args.virtme,
        args.verbose,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
