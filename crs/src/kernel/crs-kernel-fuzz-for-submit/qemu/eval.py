#!/usr/bin/env python3

import argparse
import multiprocessing
import os
import shutil
import subprocess
import sys
import time
from enum import Enum
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from typing import Optional, Union

import utils

# path constants
PATH_REPO = Path(__file__).parent.resolve()
PATH_AGENT = os.path.join(PATH_REPO, "agent")
PATH_BUILD = os.path.join(PATH_REPO, "build")
PATH_WKS = os.path.join(PATH_REPO, "workspace")

PATH_AGENT_HOST_SRC = os.path.join(PATH_REPO, "agent", "host")
PATH_AGENT_GUEST = os.path.join(PATH_REPO, "agent", "guest")
PATH_AGENT_GUEST_SRC = os.path.join(PATH_AGENT_GUEST, "guest.c")
PATH_AGENT_GUEST_UTILS_H = os.path.join(PATH_AGENT_GUEST, "utils.h")
PATH_AGENT_GUEST_INIT_C = os.path.join(PATH_AGENT_GUEST, "init.c")

PATH_WKS_ARTIFACT = os.path.join(PATH_WKS, "artifact")
PATH_WKS_ARTIFACT_BUILD = os.path.join(PATH_WKS_ARTIFACT, "build")
PATH_WKS_ARTIFACT_INSTALL = os.path.join(PATH_WKS_ARTIFACT, "install")
PATH_WKS_ARTIFACT_INSTALL_LIB = os.path.join(
    PATH_WKS_ARTIFACT_INSTALL, "lib", "x86_64-linux-gnu"
)
PATH_WKS_ARTIFACT_INSTALL_QEMU_AMD64 = os.path.join(
    PATH_WKS_ARTIFACT_INSTALL, "bin", "qemu-system-x86_64"
)
PATH_WKS_ARTIFACT_INSTALL_QEMU_IMG = os.path.join(
    PATH_WKS_ARTIFACT_INSTALL, "bin", "qemu-img"
)
PATH_WKS_ARTIFACT_DEFAULT_PROTOBUF_LIBFUZZER = os.path.join(
    PATH_WKS_ARTIFACT, "libaixcc.a"
)

# system constants
NUM_CPUS = multiprocessing.cpu_count()
KB_IN_BYTES = 1024
MB_IN_BYTES = KB_IN_BYTES * 1024
GB_IN_BYTES = MB_IN_BYTES * 1024

# qemu constants
VM_MEM_SIZE = 2 * GB_IN_BYTES
VM_DISK_NAME = "disk0"
VM_DISK_SIZE = 4 * GB_IN_BYTES
VM_IVSHMEM_FILE = "ivshmem"
VM_IVSHMEM_SIZE = 16 * MB_IN_BYTES
VM_MONITOR_SOCKET = "monitor"


def _qemu_config(
    path_build: Union[str, Path], path_install: Union[str, Path], release: bool
) -> None:
    command = [
        os.path.join(PATH_REPO, "configure"),
        # basics
        "--prefix={}".format(path_install),
        # scopes
        "--target-list=x86_64-softmmu",
        # TODO: fine-tune a list of features
        # "--without-default-features",
        # "--without-default-devices",
        "--disable-docs",
        "--disable-user",
        # features
        "--enable-tcg",
        "--enable-kvm",
        "--enable-slirp",
        "--disable-multiprocess",
    ]

    if release:
        command.extend(
            [
                "--enable-lto",
            ]
        )
    else:
        command.extend(
            [
                "--enable-debug",
            ]
        )

    subprocess.run(command, cwd=path_build, check=True)


def cmd_build(incremental: bool, release: bool, libfuzzer: str) -> None:
    # config
    if incremental:
        if not os.path.exists(PATH_WKS_ARTIFACT_BUILD):
            sys.exit("cannot run incremental build without a build directory")
        if release:
            sys.exit("cannot run build in both incremental and release mode")
    else:
        if os.path.exists(PATH_WKS_ARTIFACT):
            shutil.rmtree(PATH_WKS_ARTIFACT)

        os.makedirs(PATH_WKS_ARTIFACT, exist_ok=True)
        os.mkdir(PATH_WKS_ARTIFACT_BUILD)
        _qemu_config(PATH_WKS_ARTIFACT_BUILD, PATH_WKS_ARTIFACT_INSTALL, release)

    # build
    subprocess.run(
        ["make", "-j{}".format(NUM_CPUS)], cwd=PATH_WKS_ARTIFACT_BUILD, check=True
    )
    subprocess.run(["make", "install"], cwd=PATH_WKS_ARTIFACT_BUILD, check=True)

    # copy over the default libfuzzer with protobuf mutation
    shutil.copy2(libfuzzer, PATH_WKS_ARTIFACT_DEFAULT_PROTOBUF_LIBFUZZER)

    # agents
    os.makedirs(PATH_BUILD, exist_ok=True)
    __compile_agent_host(os.path.join(PATH_BUILD, "agent-host"), False)
    __compile_agent_host_fuzz(os.path.join(PATH_BUILD, "agent-fuzz"), libfuzzer, False)


class AgentMode(Enum):
    Shell = 0
    Test = 1
    Fuzz = 2
    Inprocess = 3


def __compile_agent_host(output: str, clean: bool):
    if clean:
        subprocess.check_call(["cargo", "clean"], cwd=PATH_AGENT_HOST_SRC)

    subprocess.check_call(["cargo", "build", "--release"], cwd=PATH_AGENT_HOST_SRC)
    shutil.copy2(
        os.path.join(PATH_AGENT_HOST_SRC, "target", "release", "qce-agent-host"),
        output,
    )


def __compile_agent_host_fuzz(output: str, libfuzzer: Optional[str], clean: bool):
    if clean:
        subprocess.check_call(["cargo", "clean"], cwd=PATH_AGENT_HOST_SRC)

    new_env = os.environ.copy()
    if libfuzzer is not None:
        new_env["CUSTOM_LIBFUZZER_PATH"] = os.path.abspath(libfuzzer)
    else:
        new_env["CUSTOM_LIBFUZZER_PATH"] = PATH_WKS_ARTIFACT_DEFAULT_PROTOBUF_LIBFUZZER

    agent_host_name = "fuzz_target_1"
    subprocess.check_call(
        ["cargo", "fuzz", "build", agent_host_name, "--release"],
        cwd=PATH_AGENT_HOST_SRC,
        env=new_env,
    )
    shutil.copy2(
        os.path.join(
            PATH_AGENT_HOST_SRC,
            "fuzz",
            "target",
            "x86_64-unknown-linux-gnu",
            "release",
            agent_host_name,
        ),
        output,
    )


def __compile_agent_guest(output: str, mode: AgentMode, simulate_virtme: bool):
    command = [
        "cc",
        "-static",
        "-std=c2x",
        "-DMODE_{}=1".format(mode.name),
        PATH_AGENT_GUEST_SRC,
        "-o",
        output,
    ]
    if simulate_virtme:
        command.append("-DVIRTME")

    # run the compilation
    subprocess.check_call(command, cwd=PATH_AGENT)


class LinuxPack(object):
    def __init__(self, base: str):
        os.makedirs(base, exist_ok=True)
        self.base = base
        self.kernel = os.path.join(base, "kernel.img")
        self.initrd = os.path.join(base, "initrd.img")
        self.disk = os.path.join(base, "disk.qcow2")
        self.harness_src = os.path.join(base, "harness.c")
        self.harness_bin = os.path.join(base, "harness")
        self.agent_guest = os.path.join(base, "agent-guest")
        self.agent_host = os.path.join(base, "agent-host")


def _prep_linux(
    workdir: str,
    kernel: str,
    harness: str,
    blob: Optional[str],
    libfuzzer: Optional[str],
    in_process_mode: Optional[bool],
    simulate_virtme: bool,
) -> LinuxPack:
    # sanity check and derive modes
    if blob is None:
        assert in_process_mode is not None
        if in_process_mode:
            assert libfuzzer is None
            mode = AgentMode.Inprocess
        else:
            mode = AgentMode.Fuzz
    else:
        assert libfuzzer is None
        assert in_process_mode is None
        mode = AgentMode.Test

    # clear previous states
    if os.path.exists(workdir):
        shutil.rmtree(workdir)
    pack = LinuxPack(workdir)

    # copy over the kernel image
    if not os.path.exists(kernel):
        sys.exit("kernel image does not exist: {}".format(kernel))
    shutil.copy2(kernel, pack.kernel)

    # prepare the harness
    if mode == AgentMode.Fuzz:
        # harness needs to be patched with init and fini routines
        harness_src_dir = os.path.dirname(pack.harness_src)
        shutil.copy2(PATH_AGENT_GUEST_UTILS_H, os.path.join(harness_src_dir, "utils.h"))
        shutil.copy2(PATH_AGENT_GUEST_INIT_C, os.path.join(harness_src_dir, "init.c"))
        utils.patch_harness(harness, pack.harness_src)

        # compile the patched harness
        subprocess.check_call(
            [
                "cc",
                "-static",
                pack.harness_src,
                "-o",
                pack.harness_bin,
            ]
        )
    else:
        # copy over the harness binary (and associated files)
        shutil.copy2(harness, pack.harness_bin)

        # hacky tweak for dlsym mode
        harness_lib = harness + ".so"
        if os.path.exists(harness_lib):
            shutil.copy2(harness_lib, pack.harness_bin + ".so")

    # prepare guest agent
    __compile_agent_guest(pack.agent_guest, mode, simulate_virtme)

    # prepare host agent only for stateful fuzzing
    if mode == AgentMode.Fuzz:
        __compile_agent_host_fuzz(pack.agent_host, libfuzzer, False)

    # prepare the rootfs image
    utils.mk_rootfs(
        PATH_WKS_ARTIFACT_INSTALL_QEMU_IMG,
        pack.disk,
        VM_DISK_SIZE,
        pack.agent_guest,
        pack.harness_bin,
        blob,
        use_host_rootfs=simulate_virtme,
    )

    # prepare the init ramdisk image
    utils.mk_initramfs(pack.initrd)

    # done with the preparation
    return pack


def _exec_linux(
    pack: LinuxPack,
    loop: bool,
    verbose: bool,
    shared_folder: Optional[str],
    shared_memory: Optional[str],
    capture_output: bool,
) -> subprocess.Popen:
    # command holder
    command = [PATH_WKS_ARTIFACT_INSTALL_QEMU_AMD64]
    kernel_args = []

    # basics
    command.extend(["-m", "{}G".format(VM_MEM_SIZE // GB_IN_BYTES)])
    command.extend(["-machine", "accel=kvm"])

    # no display
    command.extend(["-vga", "none"])
    command.extend(["-display", "none"])

    # IO
    command.extend(["-parallel", "none"])
    command.extend(["-serial", "stdio"])
    if verbose:
        kernel_args.append("console=ttyS0")

    # kernel
    command.extend(["-kernel", pack.kernel])
    command.extend(["-initrd", pack.initrd])

    # disk
    command.extend(
        [
            "-drive",
            ",".join(
                [
                    "file={}".format(pack.disk),
                    "node-name={}".format(VM_DISK_NAME),
                    "if=virtio",
                    "media=disk",
                    "index=0",
                    "snapshot=on",
                ]
            ),
        ]
    )

    # shared folder
    if shared_folder is not None:
        command.extend(
            [
                "-virtfs",
                ",".join(
                    [
                        "local",
                        "path={}".format(shared_folder),
                        "mount_tag=host0",
                        "security_model=passthrough",
                        "id=host0",
                    ]
                ),
            ]
        )

    # networking
    command.extend(["-net", "none"])
    command.extend(["-device", "virtio-net-pci,netdev=n0"])
    command.extend(["-netdev", "user,id=n0"])
    kernel_args.extend(
        [
            # prevent annoying interface renaming
            "net.ifnames=0",
            "biosdevname=0",
        ]
    )

    # behaviors
    kernel_args.append("nokaslr")
    kernel_args.append("kasan.fault=panic")
    kernel_args.append("oops=panic")

    kernel_args.append("panic=-1")  # instructs the kernel to reboot immediately
    command.append("-no-reboot")  # instructs QEMU to shut down on reboot
    if loop:
        command.append("--no-shutdown")

    # VM-host communication
    if shared_memory is not None:
        # monitor
        command.extend(
            [
                "-chardev",
                "socket,id=qmp,path={},server=on,wait=off".format(
                    os.path.join(shared_memory, VM_MONITOR_SOCKET)
                ),
                "-mon",
                "chardev=qmp,mode=control",
            ]
        )

        # interaction
        command.extend(
            [
                "-object",
                "memory-backend-file,size={}M,share=on,mem-path={},prealloc=on,id=vmio".format(
                    VM_IVSHMEM_SIZE / MB_IN_BYTES,
                    os.path.join(shared_memory, VM_IVSHMEM_FILE),
                ),
                "-device",
                "ivshmem-plain,memdev=vmio,master=on",
            ]
        )

    # append kernel arguments
    if len(kernel_args) != 0:
        command.extend(["-append", " ".join(kernel_args)])

    # execute
    new_envs = os.environ.copy()
    new_envs["LD_LIBRARY_PATH"] = PATH_WKS_ARTIFACT_INSTALL_LIB

    return subprocess.Popen(
        command,
        env=new_envs,
        text=True,
        stdout=subprocess.PIPE if capture_output else None,
        stderr=subprocess.PIPE if capture_output else None,
    )


def _hacky_report_crash(path_crash: str, duplicate_in_session: Optional[str]) -> None:
    global_crash_path = os.path.join("/", "tmp", "crashes")
    os.makedirs(global_crash_path, exist_ok=True)

    while True:
        count = len(os.listdir(global_crash_path))
        try:
            with open(os.path.join(global_crash_path, str(count) + "-" + str(time.clock_gettime_ns(time.CLOCK_REALTIME) % 100000000)), "xb") as f_dst:
                with open(path_crash, "rb") as f_src:
                    shutil.copyfileobj(f_src, f_dst)

            # break the loop if we have saved it
            break
        except FileExistsError:
            # retry if in race condition
            continue

    # local duplicate if requested
    if duplicate_in_session is not None:
        local_crash_path = os.path.join(duplicate_in_session, "reporting", "crashes")
        os.makedirs(local_crash_path, exist_ok=True)
        try:
            shutil.copy2(path_crash, os.path.join(local_crash_path, str(count) + "-" + str(time.clock_gettime_ns(time.CLOCK_REALTIME) % 100000000)))
        except:
            print("local crash duplication failed and ignored")

    # remove this crash file (so we don't save it again)
    os.unlink(path_crash)


def _hacky_report_all_crashes(
    path_crash_dir: str, duplicate_in_session: Optional[str]
) -> None:
    entries = [os.path.join(path_crash_dir, i) for i in os.listdir(path_crash_dir)]
    for entry in entries:
        _hacky_report_crash(entry, duplicate_in_session)

def cmd_linux_check(kernel: str, harness: str, blob: str, virtme: bool) -> None:
    with TemporaryDirectory() as workdir:
        pack = _prep_linux(
            workdir,
            kernel,
            harness,
            blob,
            None,
            None,
            virtme,
        )
        p = _exec_linux(
            pack,
            False,
            True,
            None,
            None,
            True,
        )
        p.wait(timeout=60)

    # check whether KASAN is triggered
    assert p.stdout is not None
    for line in p.stdout.readlines():
        if "BUG: KASAN: " in line:
            print("========\n{}\n========".format(line.strip()))
            return

    # otherwise, exit with an error message
    sys.exit("KASAN not triggered")


def cmd_linux_fuzz_inprocess(
    kernel: str,
    harness: str,
    virtme: bool,
    verbose: bool,
    restart: Optional[int],
    timeout: Optional[int],
    parallel: int,
    workspace: Optional[str],
) -> None:
    with TemporaryDirectory() as workdir:
        pack = _prep_linux(
            workdir,
            kernel,
            harness,
            None,
            None,
            True,
            virtme,
        )

        # prepare workspace for every instance
        instance_dirs = []
        for i in range(parallel):
            instance_dirs.append(mkdtemp(dir=workspace))

        # record task start time
        time_fuzz_start = int(time.time())

        global_crash_path = os.path.join("/", "tmp", "crashes")
        initial_crash_num =  len(os.listdir(global_crash_path))
        
        # monitor loop
        while True:
            instance_procs = []
            for instance_dir in instance_dirs:
                p = _exec_linux(
                    pack,
                    False,
                    verbose,
                    instance_dir,
                    None,
                    False,
                )
                instance_procs.append(p)

            time_start = int(time.time())
            print("[T:{}] {} instances started".format(time_start, len(instance_procs)))

            # probing loop
            stopped_fuzzers_handled = set()
            while True:
                # keep probing the instances
                for i, p in enumerate(instance_procs):
                    if p.poll() is None:
                        continue

                    # skip if we have already investigated the instance
                    if i in stopped_fuzzers_handled:
                        continue

                    # TODO: process terminated, maybe a crash? validate it
                    instance_dir = instance_dirs[i]
                    print("a fuzzing instance stopped, check {}".format(instance_dir))

                    # report the last seed as crash
                    _hacky_report_crash(
                        os.path.join(instance_dir, "last_seed"),
                        instance_dir,
                    )

                    # mark that we have handled this stopped fuzzer
                    stopped_fuzzers_handled.add(i)

                # see if we need to halt and restart
                time_now = int(time.time())
                if restart is not None and (time_now - time_start) >= restart:
                    break

            # if we are out of the probing loop, kill all fuzzers
            for instance in instance_procs:
                instance.kill()

            # aggregate seed pool
            for i, self_dir in enumerate(instance_dirs):
                self_corpus_dir = os.path.join(self_dir, "corpus")
                if not os.path.exists(self_corpus_dir):
                    continue

                for j, friend_dir in enumerate(instance_dirs):
                    if i == j:
                        continue

                    # copy over the corpus
                    friend_corpus_dir = os.path.join(friend_dir, "corpus")
                    if not os.path.exists(friend_corpus_dir):
                        continue

                    for item in os.listdir(friend_corpus_dir):
                        item_path = os.path.join(friend_corpus_dir, item)
                        if os.path.isfile(item_path):
                            shutil.copy2(item_path, os.path.join(self_corpus_dir, item))

            time_now = int(time.time())
            print("[T:{}] corpus synchronized".format(time_now))
            
            # global_crash_path = os.path.join("/", "tmp", "crashes")
            global_crash_num =  len(os.listdir(global_crash_path))
            # exit if no crash found within timeout
            if timeout is not None:
                if (global_crash_num - initial_crash_num)== 0 and (time_now - time_fuzz_start) >= timeout:
                    print("[T:{}] exit task: No crash found within time limit.".format(time_now))
                    exit(1)
            # exit if 20 crashes found
            if (global_crash_num - initial_crash_num) >= 20 :
                print("[T:{}] exit task: More than 20 crashes found.".format(time_now))
                exit(1)



def cmd_linux_fuzz_stateful(
    kernel: str,
    harness: str,
    libfuzzer: Optional[str],
    virtme: bool,
    verbose: bool,
    restart: Optional[int],
    timeout: Optional[int],
    parallel: int,
    workspace: Optional[str],
) -> None:
    with TemporaryDirectory() as workdir:
        pack = _prep_linux(
            workdir,
            kernel,
            harness,
            None,
            libfuzzer,
            False,
            virtme,
        )

        # prepare workspace for every instance
        instance_tmps = []
        for i in range(parallel):
            instance_tmps.append((mkdtemp(dir=workspace), mkdtemp(dir=None)))

        # record task start time
        time_fuzz_start = int(time.time())

        # monitor loop
        while True:
            instance_procs = []
            for (host_workdir, ivshmem_tmp) in instance_tmps:
                # launch guest
                p_guest = _exec_linux(
                    pack,
                    True,
                    verbose,
                    None,
                    ivshmem_tmp,
                    False,
                )

                # launch host
                host_env = os.environ.copy()
                host_env["AIXCC_KERNEL_FUZZ_COMM_DIR"] = ivshmem_tmp
                host_env["AIXCC_KERNEL_FUZZ_WORK_DIR"] = host_workdir
                if verbose:
                    host_env["AIXCC_KERNEL_FUZZ_VERBOSE"] = "1"

                path_workdir_corpus = os.path.join(host_workdir, "corpus")
                os.makedirs(path_workdir_corpus, exist_ok=True)
                p_host = subprocess.Popen(
                    [pack.agent_host, path_workdir_corpus],
                    env=host_env,
                    cwd=host_workdir,
                )

                # save them
                instance_procs.append((p_host, p_guest))

            time_start = int(time.time())
            print("[T:{}] {} instances started".format(time_start, len(instance_procs)))

            # probing loop
            stopped_fuzzers_handled = set()
            while True:
                # keep probing the instances
                for i, (p_host, p_guest) in enumerate(instance_procs):
                    if p_host.poll() is None and p_guest.poll() is None:
                        continue

                    # stop both even when only one is done
                    if p_host.poll() is None:
                        p_host.kill()
                    if p_guest.poll() is None:
                        p_guest.kill()

                    # skip if we have already investigated the instance
                    if i in stopped_fuzzers_handled:
                        continue

                    # TODO: process terminated, maybe a crash? validate it
                    instance_dir = instance_tmps[i][0]
                    print("a fuzzing instance stopped, check {}".format(instance_dir))

                    # report all crashes
                    _hacky_report_all_crashes(
                        os.path.join(instance_dir, "crashes"),
                        instance_dir,
                    )

                    # mark that we have handled this stopped fuzzer
                    stopped_fuzzers_handled.add(i)

                # see if we need to halt and restart
                time_now = int(time.time())
                if restart is not None and (time_now - time_start) >= restart:
                    break

            # if we are out of the probing loop, kill all
            for (p_host, p_guest) in instance_procs:
                p_host.kill()
                p_guest.kill()

            # hacky: report remaining crashes (intended, not as a fail-safe solution)
            for (instance_dir, _instance_tmp) in instance_tmps:
                instance_crashes_dir = os.path.join(instance_dir, "crashes")
                if not os.path.exists(instance_crashes_dir):
                    continue
                num_crashes = len(os.listdir(instance_crashes_dir))
                if num_crashes == 0:
                    continue
                print("reporting {} crashes from {}".format(num_crashes, instance_dir))
                _hacky_report_all_crashes(instance_crashes_dir, instance_dir)

            # aggregate seed pool
            for i, (self_dir, _self_tmp) in enumerate(instance_tmps):
                self_corpus_dir = os.path.join(self_dir, "corpus")
                if not os.path.exists(self_corpus_dir):
                    continue

                for j, (friend_dir, _friend_tmp) in enumerate(instance_tmps):
                    if i == j:
                        continue

                    # copy over the corpus
                    friend_corpus_dir = os.path.join(friend_dir, "corpus")
                    if not os.path.exists(friend_corpus_dir):
                        continue

                    for item in os.listdir(friend_corpus_dir):
                        item_path = os.path.join(friend_corpus_dir, item)
                        if os.path.isfile(item_path):
                            shutil.copy2(item_path, os.path.join(self_corpus_dir, item))

            # TODO: cmin is not done! Need to confirm some tech details first.

            time_now = int(time.time())
            print("[T:{}] corpus synchronized".format(time_now))

            global_crash_path = os.path.join("/", "tmp", "crashes")
            global_crash_num =  len(os.listdir(global_crash_path))
            # exit if no crash found within timeout
            if timeout is not None:
                if global_crash_num == 0 and (time_now - time_fuzz_start) >= timeout:
                    print("[T:{}] exit task: No crash found within time limit.".format(time_now))
                    exit(1)
            # exit if 20 crashes found
            if global_crash_num > 20 :
                print("[T:{}] exit task: More than 20 crashes found.".format(time_now))
                exit(1)


def main() -> None:
    # args
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")

    #
    # build commands
    #

    parser_init = subparsers.add_parser("init")
    parser_init.add_argument("--force", action="store_true")

    parser_build = subparsers.add_parser("build")
    parser_build.add_argument("--incremental", action="store_true")
    parser_build.add_argument("--release", action="store_true")
    parser_build.add_argument("--libfuzzer", required=True)

    #
    # exec commands
    #

    parser_linux = subparsers.add_parser("linux")
    sub_linux = parser_linux.add_subparsers(dest="cmd_linux")

    parser_linux_check = sub_linux.add_parser("check")
    parser_linux_check.add_argument("--kernel", required=True)
    parser_linux_check.add_argument("--harness", required=True)
    parser_linux_check.add_argument("--blob", required=True)
    parser_linux_check.add_argument("--virtme", action="store_true")

    parser_linux_fuzz = sub_linux.add_parser("fuzz")
    parser_linux_fuzz.add_argument("--kernel", required=True)
    parser_linux_fuzz.add_argument("--harness", required=True)
    parser_linux_fuzz.add_argument("--libfuzzer")
    parser_linux_fuzz.add_argument("--stateful", action="store_true")
    parser_linux_fuzz.add_argument("--virtme", action="store_true")
    parser_linux_fuzz.add_argument("--verbose", action="store_true")
    parser_linux_fuzz.add_argument("--restart", type=int)
    parser_linux_fuzz.add_argument("--timeout", type=int)
    parser_linux_fuzz.add_argument("--parallel", type=int, default=1)
    parser_linux_fuzz.add_argument("--workspace")

    # actions
    args = parser.parse_args()
    if args.command == "build":
        cmd_build(args.incremental, args.release, args.libfuzzer)
        return

    if args.command == "linux":
        if args.cmd_linux == "check":
            cmd_linux_check(args.kernel, args.harness, args.blob, args.virtme)
            return

        if args.cmd_linux == "fuzz":
            if args.stateful:
                cmd_linux_fuzz_stateful(
                    args.kernel,
                    args.harness,
                    args.libfuzzer,
                    args.virtme,
                    args.verbose,
                    args.restart,
                    args.timeout,
                    args.parallel,
                    args.workspace,
                )
            else:
                cmd_linux_fuzz_inprocess(
                    args.kernel,
                    args.harness,
                    args.virtme,
                    args.verbose,
                    args.restart,
                    args.timeout,
                    args.parallel,
                    args.workspace,
                )
            return

        parser_linux.print_help()
        return

    # all other cases
    parser.print_help()


if __name__ == "__main__":
    main()
