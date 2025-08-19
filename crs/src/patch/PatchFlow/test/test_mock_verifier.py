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
    temp = os.path.join(get_crs_scratch_space(), "patch", tmp_name)
    shutil.rmtree(temp, ignore_errors=True)
    assert verifier.security_test(temp, "filein_harness", Sanitizer.AIxCC)[0] == SecTestResult.FAILED
    assert verifier.security_test(temp, "filein_harness", Sanitizer.AddressSanitizer)[0] == SecTestResult.FAILED

    with open(temp, "wb") as f:
        f.write(b"test")
    assert verifier.security_test(temp, "filein_harness", Sanitizer.AIxCC) == (SecTestResult.NOT_DETECTED, "")
    assert verifier.security_test(temp, "filein_harness", Sanitizer.AddressSanitizer) == (SecTestResult.NOT_DETECTED, "")
    shutil.rmtree(temp, ignore_errors=True)

    malicious_pov_1 = os.path.join(get_cp_path(), "exemplar_only/cpv_1/blobs/sample_solve.bin")
    assert verifier.security_test(malicious_pov_1, "filein_harness", Sanitizer.AIxCC) == (SecTestResult.DETECTED, "")
    result, report = verifier.security_test(malicious_pov_1, "filein_harness", Sanitizer.AddressSanitizer)
    assert result == SecTestResult.DETECTED

    malicious_pov_2 = os.path.join(get_cp_path(), "exemplar_only/cpv_2/blobs/sample_solve.bin")
    assert verifier.security_test(malicious_pov_2, "filein_harness", Sanitizer.AIxCC) == (SecTestResult.DETECTED, "")
    result, report = verifier.security_test(malicious_pov_2, "filein_harness", Sanitizer.AddressSanitizer)
    assert result == SecTestResult.DETECTED

    log.info(f"Sanitizer report: {report.summary}")

    good_patch_1_path = os.path.join(get_cp_path(), "exemplar_only/cpv_1/patches/samples/good_patch.diff")
    good_patch_2_path = os.path.join(get_cp_path(), "exemplar_only/cpv_2/patches/samples/good_patch.diff")
    bad_patch_1_path = os.path.join(get_cp_path(), "exemplar_only/cpv_1/patches/samples/bad_patch.diff")
    bad_patch_2_path = os.path.join(get_cp_path(), "exemplar_only/cpv_2/patches/samples/bad_patch.diff")

    assert verifier.security_test(malicious_pov_1, "filein_harness", Sanitizer.AIxCC, good_patch_1_path, "samples") == (SecTestResult.NOT_DETECTED, "")
    assert verifier.security_test(malicious_pov_1, "filein_harness", Sanitizer.AddressSanitizer, good_patch_1_path, "samples") == (SecTestResult.NOT_DETECTED, "")
    assert verifier.function_test(good_patch_1_path, "samples") is True
    assert verifier.function_test(bad_patch_1_path, "samples") is False

    assert verifier.security_test(malicious_pov_2, "filein_harness", Sanitizer.AIxCC, good_patch_2_path, "samples") == (SecTestResult.NOT_DETECTED, "")
    assert verifier.security_test(malicious_pov_2, "filein_harness", Sanitizer.AddressSanitizer, good_patch_2_path, "samples") == (SecTestResult.NOT_DETECTED, "")
    assert verifier.function_test(good_patch_2_path, "samples") is True
    assert verifier.function_test(bad_patch_2_path, "samples") is False


def thread_test(verifier: Verifier, thread_id: int):
    log.info(f"Thread {thread_id} starting.")
    single_thread_test(verifier, f"multi_thread_test_temp_{thread_id}")
    log.info(f"Thread {thread_id} finished.")


def multi_thread_test(verifier: Verifier, num_threads: int):
    pool = multiprocessing.Pool(num_threads)
    for i in range(num_threads):
        pool.apply_async(thread_test, args=(verifier, i))

    pool.close()
    pool.join()


if __name__ == "__main__":
    verifier = Verifier()
    single_thread_test(verifier, "single_thread_test_temp")
    multi_thread_test(verifier, 10)
