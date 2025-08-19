import json
import os.path
import shutil
import tempfile
from typing import List

import yaml
from git import Repo
from helper import *
import db

LAST_COMMIT = None  # for incremental compilation


def find_harness_bitcode(commit):
    bc_path = get_bc_path(commit)
    return [os.path.join(root, file) for root, dirs, files in os.walk(bc_path)
            for file in files if file.endswith(".bc")]


@time_it
def slice_target(commit: str, changed_map: dict):
    bc_files = find_harness_bitcode(commit)
    srcroot = get_bc_path(commit)
    changed_func_file = f"{srcroot}/changed_func.txt"

    changed_data = ""
    for changed_file, change_funs in changed_map.items():
        for changed_fun in change_funs:
            changed_data += f"{changed_file} {changed_fun}\n"
    log.info(f"Slice target at commit {commit[:7]}")

    with open(changed_func_file, "w") as target_list_file:
        target_list_file.write(changed_data)
    with tempfile.TemporaryDirectory() as output_dir:
        cmds = [
            f"{TOOLS_PATH}/kint/analyzer", "--callgraph=true", "--slicing=true",
            f"--srcroot={srcroot}",
            f"--multi={changed_func_file}",
            f"--output={output_dir}",
        ]
        cmds += bc_files
        log.debug("Run kint analyzer: " + " ".join(cmds))
        process = None
        try:
            with TimeoutManager(60 * 10):  # 10 minutes
                process = subprocess.Popen(cmds, cwd=srcroot, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                stdout, stderr = process.communicate()
                print(stdout.decode('utf-8'), flush=True)
                print(stderr.decode('utf-8'), flush=True)
        except TimeoutError:
            log.warning("Slice target timeout, skipping...")
        except Exception as e:
            if process is not None:
                process.kill()
            log.error(f"Error running kint analyzer: {e}")

        files_to_process = [os.path.join(output_dir, f) for f in os.listdir(output_dir)
                            if f.endswith('slicing_func_result_verbose')]
        unique_funcs = set()
        for file_path in files_to_process:
            with open(file_path, 'r') as file:
                unique_funcs.update(line.strip() for line in file)
        with open(f"{srcroot}/slicing_func_result_verbose", 'w') as output_file:
            output_file.writelines(f"{func}\n" for func in sorted(unique_funcs))


@time_it
def slice_result_analysis(commit: str):
    srcroot = get_bc_path(commit)
    harness_func_file = f"{srcroot}/funcs.txt"
    verbose_slicing_file = f"{srcroot}/slicing_func_result_verbose"

    if not os.path.exists(verbose_slicing_file):
        log.warning(f"Slice result analysis, {verbose_slicing_file} not found, skipping...")
        return

    assert (isinstance(CP_CONFIG.CP_HARNESSES, dict))
    for harness_id in CP_CONFIG.CP_HARNESSES:
        harness = CP_CONFIG.CP_HARNESSES[harness_id]
        source, binary, name = harness['source'], harness['binary'], harness['name']
        bc_paths = [bc_file for bc_file in find_harness_bitcode(commit)
                    if f"{os.path.basename(source)}.bc" == os.path.basename(bc_file)]
        if len(bc_paths) == 0:
            log.error(f"Not found bitcode for {name}({source}) in commit {commit[:7]}")
            continue
        bc_path = bc_paths[0]
        log.success(f"Found bitcode for {name}({source}) in commit {commit[:7]}: {bc_path}")
        remove_file(harness_func_file)
        process = subprocess.Popen([f"{TOOLS_PATH}/kint/funcWriter", bc_path], cwd=srcroot,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        stdout, stderr = process.communicate()
        print(stdout.decode('utf-8'), flush=True)

        if not os.path.exists(harness_func_file):
            log.warning(f"Slice result analysis, {harness_func_file} not found, skipping...")
            continue

        log.info(f"Reading {harness_func_file} and {verbose_slicing_file}")
        harness_funcs = set(line.strip() for line in open(harness_func_file))
        verbose_funcs = set(line.strip() for line in open(verbose_slicing_file))

        hit = harness_funcs & verbose_funcs
        log.success(f"{name}({source}) Hit {len(hit)} out of {len(harness_funcs)} in commit {commit[:7]}")
        if len(hit) == 0:
            log.warning(f"{name}({source}) harness has no hit, skipping...")
            continue

        os.makedirs(get_slice_path(), exist_ok=True)
        slice_path = f"{get_slice_path()}/slice_{commit}_{harness_id}.txt"
        with open(slice_path, "w") as f:
            f.write('\n'.join(verbose_funcs))

        db.insert_suft_row(
            cp_name=CP_CONFIG.CP_NAME,
            harness_id=harness_id,
            harness_name=name,
            commit_id=commit,
            slicing_results=slice_path
        )


def read_project_yaml(file_path):
    with open(file_path) as f:
        try:
            data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            log.error(f"Error parsing {file_path}: {e}")
            sys.exit(1)
    if "language" not in data:
        log.error("language not found in project.yaml")
        sys.exit(1)
    CP_CONFIG.CP_LANG = data['language']
    log.success(f'CP_LANG: {CP_CONFIG.CP_LANG}')
    if CP_CONFIG.CP_LANG.lower() == "java":
        log.error("java is not supported")
        sys.exit(0)  # Set the return value to 0 to avoid restarting the container

    if "cp_name" not in data:
        log.error("cp_name not found in project.yaml")
        sys.exit(1)
    CP_CONFIG.CP_NAME = data['cp_name']
    log.success(f'CP_NAME: {CP_CONFIG.CP_NAME}')

    kasan_existed = False
    sanitizers = data.get('sanitizers', {})
    for sanitizer_id, sanitizer_name in sanitizers.items():
        if "KASAN" in sanitizer_name.upper():
            kasan_existed = True
            break

    if CP_CONFIG.CP_NAME == "linux kernel" or kasan_existed:
        log.error("linux kernel is not supported")
        sys.exit(0)  # Set the return value to 0 to avoid restarting the container

    if "cp_sources" not in data:
        log.error("cp_sources not found in project.yaml")
        sys.exit(1)

    cp_sources = list(data['cp_sources'].keys())
    if len(cp_sources) != 1:
        log.error("cp_sources should have exactly one entry in project.yaml")
        sys.exit(1)
    CP_CONFIG.CP_SOURCES_NAME = cp_sources[0]
    log.success(f'CP_SOURCES_NAME: {CP_CONFIG.CP_SOURCES_NAME}')

    CP_CONFIG.REPO_REF = data['cp_sources'][CP_CONFIG.CP_SOURCES_NAME]['ref']
    log.success(f'REPO_REF: {CP_CONFIG.REPO_REF}')

    if "harnesses" not in data:
        log.error("harnesses not found in project.yaml")
        sys.exit(1)

    CP_CONFIG.CP_HARNESSES = data['harnesses']
    log.success(f"CP_HARNESSES: {len(CP_CONFIG.CP_HARNESSES)} harnesses found")


def env_patch(cp_path):
    env_project = f"{cp_path}/.env.project"
    env_docker = f"{cp_path}/.env.docker"
    project_add = (
        f'\nCP_DOCKER_EXTRA_ARGS="${{CP_DOCKER_EXTRA_ARGS}} -v {AIXCC_CRS_SCRATCH_SPACE}:{AIXCC_CRS_SCRATCH_SPACE}"'
    )
    with open(env_project, "a") as f:
        f.write(project_add)

    docker_add = (
        f"\nCC={SAN_CLANG}"
        f"\nCXX={SAN_CLANGPP}"
        f"\nCCC={SAN_CLANGPP}"
    )
    if CP_CONFIG.CP_SOURCES_NAME == "linux_kernel":
        docker_add += f'\nCP_BASE_BUILD_SUFFIX="CC=$CC"'

    with open(env_docker, "a") as f:
        f.write(docker_add)


def run_command(cp_path, command_name, *args, verbose=False, force_exit=False):
    command = ["./run.sh"]
    if verbose:
        command.append("-v")
    if force_exit:
        command.append("-x")
    command.append(command_name)
    command.extend(args)

    log.info(f"Run command, command={' '.join(command)}, cwd={cp_path}")
    result = subprocess.run(command, cwd=cp_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    return result


@time_it
def fake_cp_build(commit, inc_compile=True):
    log.info(f"Build commit {commit[:7]} {'with' if inc_compile else 'without'} incremental compilation")
    if LAST_COMMIT == commit:
        log.warning(f"Current commit matches previous, likely due to compile error; skipping.")
        return

    CP_CONFIG.CP_REPO.git.checkout(commit)
    copy_cp_path = get_cp_path(commit)
    src_path = get_cp_src_path(commit)
    last_src_path = get_cp_src_path(LAST_COMMIT) if LAST_COMMIT is not None else None

    os.makedirs(f"{copy_cp_path}/work", exist_ok=True)
    os.makedirs(f"{copy_cp_path}/out", exist_ok=True)

    for f in ["run.sh", ".env.docker", ".env.project", "project.yaml"]:
        shutil.copy(f"{CP_CONFIG.CP_PATH}/{f}", f"{copy_cp_path}/{f}")
    rsync_copy(f"{CP_CONFIG.CP_PATH}/container_scripts", f"{copy_cp_path}/container_scripts")
    rsync_copy(last_src_path or f"{CP_CONFIG.CP_PATH}/src", src_path)
    env_patch(copy_cp_path)

    patch_file = None
    if LAST_COMMIT is not None and inc_compile is True:
        assert isinstance(CP_CONFIG.CP_REPO, Repo)
        os.makedirs(get_patch_path(), exist_ok=True)
        patch_file = f"{get_patch_path()}/diff_{LAST_COMMIT[:7]}_{commit[:7]}.patch"
        CP_CONFIG.CP_REPO.git.diff(LAST_COMMIT, commit, output=patch_file)

        if not git_patch_check(f"{src_path}/{CP_CONFIG.CP_SOURCES_NAME}", patch_file):
            log.warning("Patch check failed, abandon incremental compilation")
            inc_compile = False

    if inc_compile is False:
        rsync_copy(f"{CP_CONFIG.CP_PATH}/src", src_path)
        patch_file = None

    if patch_file is None:
        result = run_command(copy_cp_path, "build", verbose=True, force_exit=True)
    else:
        result = run_command(copy_cp_path, "build", patch_file, f"{CP_CONFIG.CP_SOURCES_NAME}/", verbose=True,
                             force_exit=True)

    rsync_copy(src_path, get_bc_path(commit), include=['*.bc', '*/'], exclude=['*'])
    if result.returncode == 0:
        log.success(f"Build {src_path} success")
        with open(f"{get_bc_path(commit)}/build_ok", "a"):
            pass
    else:
        if inc_compile is True:
            log.warning("Retry build without incremental compilation")
            fake_cp_build(commit, inc_compile=False)
        else:
            with open(f"{get_bc_path(commit)}/build_failure", "a"):
                pass
            log.error(f"Build {src_path} failed")
            log.warning(f"Build stderr log:\n{result.stderr}")


@time_it
def compile_bitcode(commit: str):
    global LAST_COMMIT
    commit_short = commit[:7]
    if os.path.exists(f"{get_bc_path(commit)}/build_ok"):
        log.info(f"Skipping compilation for commit {commit_short} because it is already compiled successfully.")
    elif os.path.exists(f"{get_bc_path(commit)}/build_failure"):
        log.warning(f"Skipping compilation for commit {commit_short} because the previous compilation failed.")
    else:
        log.info(f"Compiling bitcode for commit {commit_short}.")
        fake_cp_build(commit)
    LAST_COMMIT = commit


@time_it
def run_analyzer_get_changed(raw_bc, patched_bc):
    log.info(f"LLVM-Diff Bitcode: {raw_bc}, {patched_bc}")
    cmd = [
        MY_DIFF_PATH, raw_bc, patched_bc
    ]
    subprocess.run(cmd, text=True, capture_output=True, check=False)
    fun = set()
    try:
        result = subprocess.run(cmd, text=True, capture_output=True)
        for line in result.stderr.splitlines():
            if line.startswith("in function "):
                fun.add(line.split(' ')[2][:-1])
    except subprocess.CalledProcessError:
        log.warning(f"Error: {cmd} failed")
    return list(fun)


@time_it
def analyze_bitcode(commit_a: Commit, commit_b: Commit):
    def check_bitcode():
        compile_bitcode(commit_a.hexsha)  # a
        compile_bitcode(commit_b.hexsha)  # b

    log.info(f"Diff Commit {commit_a.hexsha[:7]} -> {commit_b.hexsha[:7]}")
    changed = get_commit_changes(commit_a, commit_b)
    log.success(f"Commit {commit_a.hexsha[:7]} -> {commit_b.hexsha[:7]} diff file changes: {changed}")

    source_extensions = ('.h', '.c', '.cpp', '.cc', '.cxx', '.c++', '.hpp', '.hh', '.hxx', '.h++')
    for changed_filename in changed:
        if changed_filename.endswith(source_extensions):
            break
    else:
        log.info("Not found any source code changes, skipping...")
        return

    check_bitcode()
    diff_files = diff_path(get_bc_path(commit_a.hexsha), get_bc_path(commit_b.hexsha))
    changed_map = {}
    for bc_name in diff_files:
        if not bc_name.endswith('.bc'):
            continue
        source_name = bc_name[:-3]
        patched_bc = f"{get_bc_path(commit_a.hexsha)}/{bc_name}"
        raw_bc = f"{get_bc_path(commit_b.hexsha)}/{bc_name}"
        bc_changed = run_analyzer_get_changed(raw_bc, patched_bc)
        if len(bc_changed) == 0:
            continue
        changed_map[source_name] = bc_changed
    log.success(f'Commit {commit_a.hexsha[:7]} -> {commit_b.hexsha[:7]} diff function changes: {changed_map}')

    os.makedirs(get_changed_path(), exist_ok=True)
    with open(f"{get_changed_path()}/{get_changed_filename(commit_a.hexsha, commit_b.hexsha)}", "w") as f:
        json.dump(changed_map, f)

    if len(changed_map) == 0:
        log.warning(f"Diff function changes is empty, skipping kint slice...")
        return

    for result_file in ["slicing_func_result", "slicing_func_result_verbose", "slicing_func_blacklist",
                        "slicing_result", "slicing_result_verbose", "total_basicblock", "callgraph_result"]:
        remove_file(f"{get_project_src_path(commit_b.hexsha)}/{result_file}")

    slice_target(commit_b.hexsha, changed_map)
    slice_result_analysis(commit_b.hexsha)


def analyze_commits(all_commits: List[Commit]):
    commit_a = all_commits[0]
    for commit_b in all_commits[1:]:
        analyze_bitcode(commit_a, commit_b)
        commit_a = commit_b


def init_env(read_only_cp_path: str):
    CP_CONFIG.CP_PATH = get_cp_path("origin")
    rsync_copy(f"{ROOT}/tools", TOOLS_PATH)
    rsync_copy(read_only_cp_path, CP_CONFIG.CP_PATH)
    subprocess.run(['git', 'config', '--global', '--add', 'safe.directory', '*'])


def finish():
    db.insert_suft_row(
        cp_name=CP_CONFIG.CP_NAME,
        harness_id="END",
        harness_name="END",
        commit_id="END",
        slicing_results="END"
    )
    log.success("Finished")


def run():
    if len(sys.argv) != 2:
        print("USAGE: python3 run.py <challenge_project_path>")
        sys.exit(1)

    read_only_cp_path = sys.argv[1]
    read_project_yaml(f"{read_only_cp_path}/project.yaml")
    init_env(read_only_cp_path)

    CP_CONFIG.CP_REPO = Repo(get_project_src_path("origin"))
    all_commits = list(CP_CONFIG.CP_REPO.iter_commits(CP_CONFIG.REPO_REF))[::-1]
    log.success(f"This CP has {len(all_commits)} commits to analyze")
    analyze_commits(all_commits)
    finish()


if __name__ == '__main__':
    run()
