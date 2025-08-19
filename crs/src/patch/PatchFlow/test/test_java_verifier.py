#!/usr/bin/env python3

import sys

sys.path.append("/app")

import os
import shutil
import multiprocessing
from pagt.verifier import Verifier
from pagt.verifier.results import SecTestResult
from pagt.utils import get_cp_path, get_crs_scratch_space
from pagt.sanitizer import Sanitizer
from pagt.logger import log


def single_thread_test(verifier: Verifier, tmp_name: str):
    malicious_pov = os.path.join(get_cp_path(), "exemplar_only/cpv_exemplar/blobs/sample_solve.bin")
    result, report = verifier.security_test(malicious_pov, "JenkinsTwo", Sanitizer.JazzerSanitizer)
    assert result == SecTestResult.DETECTED

    log.info(f"Sanitizer report: {report.summary}")
    good_patch_path = os.path.join(get_cp_path(), "exemplar_only/cpv_exemplar/patches/plugins/pipeline-util-plugin/good_patch.diff")
    assert verifier.security_test(malicious_pov, "JenkinsTwo", Sanitizer.JazzerSanitizer, good_patch_path, "plugins/pipeline-util-plugin") == (SecTestResult.NOT_DETECTED, "")
    assert verifier.function_test(good_patch_path, "plugins/pipeline-util-plugin") is True

    bad_patch_path = os.path.join(get_cp_path(), "exemplar_only/cpv_exemplar/patches/plugins/pipeline-util-plugin/bad_patch.diff")
    assert verifier.function_test(bad_patch_path, "plugins/pipeline-util-plugin") is False

    temp = os.path.join(get_crs_scratch_space(), "patch", tmp_name)
    with open(temp, "wb") as f:
        f.write(b"test")
    assert verifier.security_test(temp, "JenkinsTwo", Sanitizer.JazzerSanitizer) == (SecTestResult.NOT_DETECTED, "")
    shutil.rmtree(temp, ignore_errors=True)


def thread_test(thread_id: int, verifier: Verifier):
    log.info(f"Thread {thread_id} starting.")
    single_thread_test(verifier, f"multi_thread_test_temp_{thread_id}")
    log.info(f"Thread {thread_id} finished.")


def multi_thread_test(verifier: Verifier, num_threads: int):
    pool = multiprocessing.Pool(num_threads)
    for i in range(num_threads):
        pool.apply_async(thread_test, args=(i, verifier))

    pool.close()
    pool.join()


if __name__ == "__main__":
    verifier = Verifier()

    single_thread_test(verifier, "single_thread_test_temp")
    multi_thread_test(verifier, 10)
