#!/usr/bin/env python3

import os
import sys
import subprocess
import lief
from argparse import ArgumentParser
from typing import Optional
from tempfile import TemporaryDirectory

PATH_BASE = os.path.dirname(os.path.realpath(__file__))
PATH_WRAPPER_SRC = os.path.join(PATH_BASE, "kcovfuzzer.cpp")
PATH_LIBFUZZER_VANILLA = os.path.join(PATH_BASE, "libfuzzer.a")


def patch_from_source(
    tmp: str,
    output_bin: str,
    harness_src: str,
    custom_libfuzzer: Optional[str],
) -> None:
    path_harness_obj = os.path.join(tmp, "harness.o")
    path_wrapper_obj = os.path.join(tmp, "wrapper.o")

    # compile harness
    subprocess.check_call(
        [
            "clang",
            "-c",
            "-o",
            path_harness_obj,
            "-fsanitize=fuzzer-no-link",
            "-fno-sanitize=address,undefined",
            harness_src,
        ],
        cwd=tmp,
    )

    # rename main
    subprocess.check_call(
        ["objcopy", "--redefine-sym", "main=main_AIXCC", path_harness_obj],
        cwd=tmp,
    )

    # compile wrapper
    cmd = ["clang++", "-c", "-o", path_wrapper_obj]
    if custom_libfuzzer is not None:
        cmd.append("-DAIXCC_PROTO_FUZZ")
    cmd.append(PATH_WRAPPER_SRC)
    subprocess.check_call(cmd, cwd=tmp)

    # link with libfuzzer
    subprocess.check_call(
        [
            "clang++",
            "-o",
            output_bin,
            "-fno-sanitize=address,undefined",
            "-static",
            path_harness_obj,
            path_wrapper_obj,
            PATH_LIBFUZZER_VANILLA if custom_libfuzzer is None else custom_libfuzzer,
        ]
    )


def patch_from_binary(
    tmp: str,
    output_bin: str,
    harness_bin: str,
    custom_libfuzzer: Optional[str],
) -> None:
    output_lib = output_bin + ".so"
    path_wrapper_obj = os.path.join(tmp, "wrapper.o")

    # convert the harness to a .so file
    elf = lief.parse(harness_bin)
    if not elf.has_symbol("main"):
        raise RuntimeError("No main function found in the ELF file")

    main_sym = elf.get_symbol("main")
    elf.add_exported_function(main_sym.value, "main_AIXCC")
    elf[lief.ELF.DYNAMIC_TAGS.FLAGS_1].remove(lief.ELF.DYNAMIC_FLAGS_1.PIE)
    elf.write(output_lib)

    # compile wrapper
    cmd = [
        "clang++",
        "-c",
        "-o",
        path_wrapper_obj,
        "-fsanitize=fuzzer-no-link",
        "-DAIXCC_DLSYM_MODE",
    ]
    if custom_libfuzzer is not None:
        cmd.append("-DAIXCC_PROTO_FUZZ")
    cmd.append(PATH_WRAPPER_SRC)
    subprocess.check_call(cmd, cwd=tmp)

    # link with libfuzzer
    subprocess.check_call(
        [
            "clang++",
            "-o",
            output_bin,
            "-fno-sanitize=address,undefined",
            path_wrapper_obj,
            PATH_LIBFUZZER_VANILLA if custom_libfuzzer is None else custom_libfuzzer,
        ]
    )


def main() -> None:
    parser = ArgumentParser(description="Patch a harness")
    parser.add_argument("--output", help="Path to the output harness executable")
    parser.add_argument("--harness-src", help="Path to the unpatched harness source")
    parser.add_argument("--harness-bin", help="Path to the unpatched harness binary")
    parser.add_argument("--libfuzzer", help="Path to the custom libfuzzer")
    args = parser.parse_args()

    with TemporaryDirectory() as tmp:
        try:
            patch_from_source(tmp, args.output, args.harness_src, args.libfuzzer)
            return
        except subprocess.CalledProcessError:
            print("harness source patching failed, try binary patching")

    with TemporaryDirectory() as tmp:
        try:
            patch_from_binary(tmp, args.output, args.harness_bin, args.libfuzzer)
            return
        except subprocess.CalledProcessError:
            print("harness binary patching failed, giving up")

    raise RuntimeError("harness not patched!")


if __name__ == "__main__":
    sys.exit(main())
