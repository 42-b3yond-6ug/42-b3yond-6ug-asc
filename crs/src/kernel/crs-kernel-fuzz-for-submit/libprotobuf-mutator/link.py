#!/usr/bin/env python3

import os
import shutil
import subprocess
from typing import Optional
from tempfile import TemporaryDirectory
from argparse import ArgumentParser


PATH_BASE = os.path.dirname(os.path.realpath(__file__))

PATH_BUILD = os.path.join(PATH_BASE, "build")
PATH_PROTOBUF_SRC = os.path.join(PATH_BASE, "aixcc", "fuzzinput.proto")


def _ar_extract(path_lib: str, path_dir: str) -> None:
    os.makedirs(path_dir, exist_ok=True)
    subprocess.check_call(["llvm-ar", "x", path_lib], cwd=path_dir)


def _build(protobuf_src: Optional[str], output: str) -> None:
    # decide whether to re-initialize the cmake config
    if protobuf_src is None:
        if os.path.exists(PATH_BUILD):
            shutil.rmtree(PATH_BUILD)
        os.makedirs(PATH_BUILD, exist_ok=True)

        # config
        subprocess.check_call(
            [
                "cmake",
                PATH_BASE,
                "-G",
                "Ninja",
                "-DCMAKE_C_COMPILER=clang",
                "-DCMAKE_CXX_COMPILER=clang++",
                "-DLIB_PROTO_MUTATOR_DOWNLOAD_PROTOBUF=ON",
            ],
            cwd=PATH_BUILD,
        )
    else:
        if not os.path.exists(PATH_BUILD):
            raise RuntimeError("incremental build can only run after initial build")

        # copy over the source for incremental build
        shutil.copy2(protobuf_src, PATH_PROTOBUF_SRC)

    # build
    subprocess.check_call(["ninja", "aixcc/libaixccfuzzer.a"], cwd=PATH_BUILD)

    # prepare the static archive
    with TemporaryDirectory() as tmp_archive:
        # copy over objects in dependencies
        deps_root = os.path.join(
            PATH_BUILD,
            "external.protobuf",
            "src",
            "external.protobuf-build",
            "third_party",
        )
        for base, _, files in os.walk(deps_root):
            rel_base = os.path.relpath(os.path.abspath(base), deps_root)
            for item in files:
                if item.endswith(".o"):
                    archive_base = os.path.join(tmp_archive, rel_base)
                    os.makedirs(archive_base, exist_ok=True)
                    shutil.copy2(
                        os.path.join(base, item),
                        os.path.join(archive_base, item),
                    )

        # extract library archives
        _ar_extract(
            os.path.join(
                PATH_BUILD,
                "external.protobuf",
                "lib",
                "libprotobuf.a",
            ),
            os.path.join(tmp_archive, "libprotobuf"),
        )
        _ar_extract(
            os.path.join(
                PATH_BUILD,
                "src",
                "libfuzzer",
                "libprotobuf-mutator-libfuzzer.a",
            ),
            os.path.join(tmp_archive, "libprotobuf-mutator-libfuzzer"),
        )
        _ar_extract(
            os.path.join(
                PATH_BUILD,
                "src",
                "libprotobuf-mutator.a",
            ),
            os.path.join(tmp_archive, "libprotobuf-mutator"),
        )
        _ar_extract(
            os.path.join(
                PATH_BUILD,
                "libfuzzer",
                "libfuzzer.a",
            ),
            os.path.join(tmp_archive, "libfuzzer"),
        )
        _ar_extract(
            os.path.join(
                PATH_BUILD,
                "aixcc",
                "libaixccfuzzer.a",
            ),
            os.path.join(tmp_archive, "aixcc-libaixccfuzzer"),
        )
        _ar_extract(
            os.path.join(
                PATH_BUILD,
                "aixcc",
                "libfuzzinput-proto.a",
            ),
            os.path.join(tmp_archive, "aixcc-libfuzzinput-proto"),
        )

        # re-pack into the same library
        object_files = []
        for base, _, files in os.walk(tmp_archive):
            for item in files:
                if item.endswith(".o"):
                    object_files.append(os.path.join(base, item))

        subprocess.check_call(
            ["llvm-ar", "rcs", output, *object_files],
            cwd=tmp_archive,
        )


def main() -> None:
    # args
    parser = ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--protobuf")

    # actions
    args = parser.parse_args()
    _build(args.protobuf, args.output)


if __name__ == "__main__":
    main()
