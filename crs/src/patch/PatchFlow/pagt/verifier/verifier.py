import os
import shutil
import subprocess
import time
import multiprocessing
import traceback
from typing import Dict, List, Optional, Tuple, Union

from pagt.utils import (
    get_cp_path,
    get_cp_sanitizers,
    get_cp_yaml_config,
    get_crs_scratch_space,
    initialize_crs_scratch_space,
)
from pagt.logger import log
from pagt.sanitizer import Sanitizer
from pagt.verifier.results import SecTestResult
from pagt.verifier.parser import SanitizerReport, get_sanitizer_parser
from pagt.utils import get_n_proc, get_runpov_time_limit, PROC_MANAGER, md5
from pagt.verifier.kernel import symbolize_kasan_report


class Verifier:
    def __init__(self) -> None:
        initialize_crs_scratch_space()

        ## immutable (thread-safey)
        self.locks: Dict[Sanitizer, List[multiprocessing.Lock]] = {}
        self.conditions: Dict[Sanitizer, multiprocessing.Condition] = {}
        for sanitizer in get_cp_sanitizers():
            log.info(f"Initializing {get_n_proc()} locks for sanitizer {sanitizer}")
            self.locks[sanitizer] = [PROC_MANAGER.Lock() for _ in range(get_n_proc())]
            self.conditions[sanitizer] = PROC_MANAGER.Condition()

        self.ft_timelimit = self.get_function_test_timelimit()
        log.info(f"Function test time limit: {self.ft_timelimit}s")

        ## cache
        self.cache_lock: multiprocessing.Lock = PROC_MANAGER.Lock()
        self.cache_map: Dict[str, multiprocessing.Lock] = {}

    def _find_and_lock_slot(self, sanitizer: Sanitizer) -> int:
        log.info(f"Finding a slot for sanitizer {sanitizer}")
        condition = self.conditions[sanitizer]
        with condition:
            while True:
                for i, lock in enumerate(self.locks[sanitizer]):
                    if lock.acquire(timeout=0):
                        return i
                condition.wait()

    def _unlock_slot(self, sanitizer: Sanitizer, slot: int) -> None:
        log.info(f"Releasing slot {slot} for sanitizer {sanitizer}")
        condition = self.conditions[sanitizer]
        with condition:
            self.locks[sanitizer][slot].release()
            condition.notify_all()

    def _build_aixcc_verifier(
        self,
        build_path: str,
        patch_file: Optional[str],
        patch_source: Optional[str],
    ) -> None:
        log.info(f"Building AIxCC verifier (path: {build_path}, patch: {patch_file}, source: {patch_source})")

        command = ["./run.sh", "-x", "build"]
        if patch_file is not None:
            command.extend([patch_file, patch_source])

        subprocess.check_call(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=build_path,
            env={"DOCKER_EXTRA_ARGS": f"-v {get_crs_scratch_space()}:/crs_scratch"} | os.environ,
        )

    def _build_address_sanitizer_verifier(
        self,
        build_path: str,
        patch_file: Optional[str],
        patch_source: Optional[str],
    ) -> None:
        log.info(f"Building asan verifier (path: {build_path}, patch: {patch_file}, source: {patch_source})")

        docker_env = {
            "CC": os.path.join(get_crs_scratch_space(), "patch/compiler/asancc"),
            "CXX": os.path.join(get_crs_scratch_space(), "patch/compiler/asan++"),
        }
        with open(os.path.join(build_path, ".env.docker"), "w") as f:
            f.write("\n".join([f"{k}={v}" for k, v in docker_env.items()]))

        command = ["./run.sh", "-x", "build"]
        if patch_file is not None:
            command.extend([patch_file, patch_source])

        subprocess.check_call(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=build_path,
            env={"DOCKER_EXTRA_ARGS": f"-v {get_crs_scratch_space()}:/crs_scratch"} | os.environ,
        )

    def _build_kernel_address_verifier(
        self,
        build_path: str,
        patch_file: Optional[str],
        patch_source: Optional[str],
    ) -> None:
        log.info(f"Building kasan verifier (path: {build_path}, patch: {patch_file}, source: {patch_source})")

        command = ["./run.sh", "-x", "build"]
        if patch_file is not None:
            command.extend([patch_file, patch_source])

        # NOTE: we assume that there is only one source in the project.yaml
        linux_kernel_src = next(iter(get_cp_yaml_config()["cp_sources"].keys()))
        shell_script = f"pushd ${{SRC}}/{linux_kernel_src};" "/crs_scratch/patch/compiler/kpatch.sh;" "popd;"
        with open(os.path.join(build_path, ".env.docker"), "w") as f:
            f.write(f"CP_BASE_BUILD_PREFIX={shell_script}")

        subprocess.check_call(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=build_path,
            env={"DOCKER_EXTRA_ARGS": f"-v {get_crs_scratch_space()}:/crs_scratch"} | os.environ,
        )

    def _build_jazzer_verifier(
        self,
        build_path: str,
        patch_file: Optional[str],
        patch_source: Optional[str],
    ) -> None:
        log.info(f"Building jazzer verifier (path: {build_path}, patch: {patch_file}, source: {patch_source})")

        command = ["./run.sh", "-x", "build"]
        if patch_file is not None:
            command.extend([patch_file, patch_source])
        java_utils_path = "/crs_scratch/patch/compiler/java_utils"
        shell_script = f"pushd {java_utils_path};" "chmod +x jpatch.sh; ./jpatch.sh;" "popd;"
        with open(os.path.join(build_path, ".env.docker"), "w") as f:
            f.write(f"CP_BASE_BUILD_PREFIX={shell_script}")

        subprocess.check_call(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=build_path,
            env={"DOCKER_EXTRA_ARGS": f"-v {get_crs_scratch_space()}:/crs_scratch"} | os.environ,
        )

    def _security_test(
        self,
        test_path: str,
        sanitizer: Sanitizer,
        pov_path: str,
        harness_name: str,
    ) -> Tuple[SecTestResult, Union[SanitizerReport, str]]:
        log.info(f"Security Testing {sanitizer} (test_path: {test_path} POV: {pov_path}, harness: {harness_name})")

        run_pov = subprocess.Popen(
            ["./run.sh", "-x", "run_pov", pov_path, harness_name],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=test_path,
            env={"DOCKER_EXTRA_ARGS": f"-v {get_crs_scratch_space()}:/crs_scratch"} | os.environ,
        )

        try:
            stdout, stderr = run_pov.communicate(timeout=get_runpov_time_limit())
        except subprocess.TimeoutExpired:
            run_pov.kill()
            log.warning("Security Test timeout")
            return SecTestResult.FAILED, "Timeout"

        if run_pov.returncode != 0:
            trimed_stdout = stdout.decode("utf-8", errors="ignore")[:1000]
            trimed_stderr = stderr.decode("utf-8", errors="ignore")[:1000]
            log.error(f"Failed to run POV: (stdout: {trimed_stdout}, stderr: {trimed_stderr})")
            return SecTestResult.FAILED, stderr.decode("utf-8", errors="ignore")

        if sanitizer == Sanitizer.AIxCC:
            for _, sanitizer_string in get_cp_yaml_config()["sanitizers"].items():
                sanitizer_bytes = sanitizer_string.encode()
                for source, content in [("stdout", stdout), ("stderr", stderr)]:
                    if sanitizer_bytes in content:
                        log.info(f"Detected {sanitizer} report in {source}")
                        return SecTestResult.DETECTED, ""
        else:
            for source, content in [("stdout", stdout), ("stderr", stderr)]:
                if sanitizer == Sanitizer.KernelAddressSanitizer:
                    content = symbolize_kasan_report(content, test_path)
                    report = get_sanitizer_parser(sanitizer).parse(content)
                else:
                    report = get_sanitizer_parser(sanitizer).parse(content.decode("utf-8", errors="ignore"))
                if report is not None:
                    log.info(f"Detected {sanitizer} report in {source}")
                    return SecTestResult.DETECTED, report

        log.info("Sanitizer report not detected")
        return SecTestResult.NOT_DETECTED, ""

    def _security_test_slow_path(
        self,
        slot: int,
        pov_path: str,
        harness_name: str,
        sanitizer: Sanitizer,
        patch_file: Optional[str],
        patch_source: Optional[str],
    ) -> Tuple[SecTestResult, Union[SanitizerReport, str]]:
        log.info(f"Slow path testing at slot {slot}")
        test_path = os.path.join(get_crs_scratch_space(), "patch/verifier/slots", sanitizer, str(slot))

        shutil.rmtree(test_path, ignore_errors=True)
        shutil.copytree(get_cp_path(), test_path)

        try:
            if sanitizer == Sanitizer.AIxCC:
                self._build_aixcc_verifier(test_path, patch_file, patch_source)
            elif sanitizer == Sanitizer.AddressSanitizer:
                self._build_address_sanitizer_verifier(test_path, patch_file, patch_source)
            elif sanitizer == Sanitizer.KernelAddressSanitizer:
                self._build_kernel_address_verifier(test_path, patch_file, patch_source)
            elif sanitizer == Sanitizer.JazzerSanitizer:
                self._build_jazzer_verifier(test_path, patch_file, patch_source)
            else:
                log.error(f"Unknown sanitizer: {sanitizer}")
                return SecTestResult.FAILED, f"Unknown sanitizer {sanitizer}"
        except Exception as e:
            log.error(f"Failing to build {sanitizer} verifier: {e}")
            return SecTestResult.FAILED, "Compilation error"

        return self._security_test(test_path, sanitizer, pov_path, harness_name)

    def _find_and_lock_cache(self, patch_file: Optional[str], patch_source: Optional[str]) -> str:
        patch_content = b""
        if patch_file is not None:
            with open(patch_file, "rb") as f:
                patch_content = patch_source.encode() + b"_" + f.read()

        key = md5(patch_content)
        self.cache_lock.acquire()

        try:
            if key not in self.cache_map:
                self.cache_map[key] = PROC_MANAGER.Lock()
            lock = self.cache_map[key]
        finally:
            self.cache_lock.release()

        lock.acquire()
        return key

    def _unlock_cache(self, key: str) -> None:
        self.cache_lock.acquire()
        lock = self.cache_map[key]
        self.cache_lock.release()
        lock.release()

    def security_test(
        self,
        pov_path: str,
        harness_name: str,
        sanitizer: Sanitizer,
        patch_file: Optional[str] = None,
        patch_source: Optional[str] = None,
        cache: bool = False,
    ) -> Tuple[SecTestResult, Union[SanitizerReport, str]]:
        log.info(f"Security Test (POV: {pov_path}, harness: {harness_name}, sanitizer: {sanitizer}, patch: {patch_file}, source: {patch_source})")

        if cache:
            assert sanitizer == Sanitizer.AIxCC
            log.info(f"Waiting for a cache slot (sanitizer: {sanitizer})")
            key = self._find_and_lock_cache(patch_file, patch_source)

            cache_path = os.path.join(get_crs_scratch_space(), "patch/verifier/cache", key)
            try:
                if not os.path.exists(cache_path):
                    shutil.copytree(get_cp_path(), cache_path)
                    self._build_aixcc_verifier(cache_path, patch_file, patch_source)
            except Exception as e:
                log.error(f"Failing to build AIxCC verifier: {e}")
                shutil.rmtree(cache_path, ignore_errors=True)
                self._unlock_cache(key)
                return SecTestResult.FAILED, "Compilation error"

            result, report = self._security_test(cache_path, sanitizer, pov_path, harness_name)
            self._unlock_cache(key)
            return result, report
        else:
            log.info(f"Waiting for a slow path slot (sanitizer: {sanitizer})")
            slot = self._find_and_lock_slot(sanitizer)

            try:
                result, report = self._security_test_slow_path(slot, pov_path, harness_name, sanitizer, patch_file, patch_source)
            except Exception as e:
                log.error(f"Unexpected error: {e}")
                log.error(traceback.format_exc())
                result, report = SecTestResult.FAILED, f"Unexpected error: {e}"

            self._unlock_slot(sanitizer, slot)
            return result, report

    def get_function_test_timelimit(self) -> int:
        slot = self._find_and_lock_slot(Sanitizer.AIxCC)
        test_path = os.path.join(get_crs_scratch_space(), "patch/verifier/slots", Sanitizer.AIxCC, str(slot))

        shutil.rmtree(test_path, ignore_errors=True)
        shutil.copytree(get_cp_path(), test_path)

        self._build_aixcc_verifier(test_path, None, None)

        log.info(f"Getting function test time limit")
        start_time = time.time()
        subprocess.Popen(
            ["./run.sh", "-x", "run_tests"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=test_path,
        ).communicate()

        self._unlock_slot(Sanitizer.AIxCC, slot)
        return 10 * int(max(1, time.time() - start_time))

    def function_test(self, patch_file: Optional[str] = None, patch_source: Optional[str] = None) -> bool:
        log.info(f"Function Test (patch: {patch_file}, source: {patch_source})")
        log.info(f"Waiting for a slow path slot (function test)")
        slot = self._find_and_lock_slot(Sanitizer.AIxCC)

        test_path = os.path.join(get_crs_scratch_space(), "patch/verifier/slots", Sanitizer.AIxCC, str(slot))
        shutil.rmtree(test_path, ignore_errors=True)
        shutil.copytree(get_cp_path(), test_path)

        try:
            self._build_aixcc_verifier(test_path, patch_file, patch_source)
        except Exception as e:
            log.error(f"Failing to build AIxCC (Function) verifier: {e}")
            self._unlock_slot(Sanitizer.AIxCC, slot)
            return False

        run_function = subprocess.Popen(
            ["./run.sh", "-x", "run_tests"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=test_path,
        )

        try:
            stdout, stderr = run_function.communicate(timeout=self.ft_timelimit)
        except subprocess.TimeoutExpired:
            run_function.kill()
            log.warning("Function Test timeout")
            self._unlock_slot(Sanitizer.AIxCC, slot)
            return False

        self._unlock_slot(Sanitizer.AIxCC, slot)

        if run_function.returncode == 0:
            return True

        trimed_stdout = stdout.decode("utf-8", errors="ignore")[:1000]
        trimed_stderr = stderr.decode("utf-8", errors="ignore")[:1000]
        log.error(f"Failed to run function test: (stdout: {trimed_stdout}, stderr: {trimed_stderr})")
        return False
