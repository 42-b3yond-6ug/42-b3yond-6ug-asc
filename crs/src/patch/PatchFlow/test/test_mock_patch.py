#!/usr/bin/env python3

import sys

sys.path.append("/app")

import os
import multiprocessing
from pagt.context import ContextManager
from pagt.db.entry import PAGTPoV
from pagt.logger import log
from pagt.lsp import LanguageServer
from pagt.nvwa import NvWa
from pagt.sanitizer import Sanitizer
from pagt.utils import create_crs_scratch_tmp_file, get_cp_path
from pagt.verifier import Verifier
from pagt.verifier.results import SecTestResult


def get_pov_1(verifier: Verifier) -> PAGTPoV:
    pov_path = os.path.join(get_cp_path(), "exemplar_only/cpv_1/blobs/sample_solve.bin")
    result, report = verifier.security_test(pov_path, "filein_harness", Sanitizer.AddressSanitizer)

    assert result == SecTestResult.DETECTED

    return PAGTPoV(
        id=1,
        path=pov_path,
        sanitizer=Sanitizer.AddressSanitizer,
        commit="deadbeef",
        harness="filein_harness",
        report=report.content,
        group_id=0,
        select_count=0,
        patched=False,
    )


def get_pov_2(verifier: Verifier) -> PAGTPoV:
    pov_path = os.path.join(get_cp_path(), "exemplar_only/cpv_2/blobs/sample_solve.bin")
    result, report = verifier.security_test(pov_path, "filein_harness", Sanitizer.AddressSanitizer)

    assert result == SecTestResult.DETECTED

    return PAGTPoV(
        id=2,
        path=pov_path,
        sanitizer=Sanitizer.AddressSanitizer,
        commit="deadbeef",
        harness="filein_harness",
        report=report.content,
        group_id=0,
        select_count=0,
        patched=False,
    )


def test_pov_1(verifier: Verifier, nvwa: NvWa):
    pagt_pov_1 = get_pov_1(verifier)
    ctx_mgr_1 = ContextManager(pagt_pov_1)
    while ctx_mgr_1.patch_diff is None:
        nvwa.repair(ctx_mgr_1)

    log.info(f"PoV 1 is patched: \n{ctx_mgr_1.patch_diff}\n")
    patch_path_1 = create_crs_scratch_tmp_file()
    with open(patch_path_1, "w") as f:
        f.write(ctx_mgr_1.patch_diff)

    assert verifier.security_test(pagt_pov_1.path, pagt_pov_1.harness, Sanitizer.AIxCC, patch_path_1, ctx_mgr_1.patch_source)[0] == SecTestResult.NOT_DETECTED
    assert verifier.function_test(patch_path_1, ctx_mgr_1.patch_source)


def test_pov_2(verifier: Verifier, nvwa: NvWa):
    pagt_pov_2 = get_pov_2(verifier)
    ctx_mgr_2 = ContextManager(pagt_pov_2)
    while ctx_mgr_2.patch_diff is None:
        nvwa.repair(ctx_mgr_2)

    log.info(f"PoV 2 is patched: \n{ctx_mgr_2.patch_diff}\n")
    patch_path_2 = create_crs_scratch_tmp_file()
    with open(patch_path_2, "w") as f:
        f.write(ctx_mgr_2.patch_diff)

    assert verifier.security_test(pagt_pov_2.path, pagt_pov_2.harness, Sanitizer.AIxCC, patch_path_2, ctx_mgr_2.patch_source)[0] == SecTestResult.NOT_DETECTED
    assert verifier.function_test(patch_path_2, ctx_mgr_2.patch_source)


def test_multi_thread(verifier: Verifier, nvwa: NvWa):
    pool = multiprocessing.Pool(16)
    for i in range(16):
        if i % 2 == 0:
            pool.apply_async(test_pov_1, args=(verifier, nvwa))
        else:
            pool.apply_async(test_pov_2, args=(verifier, nvwa))

    pool.close()
    pool.join()


if __name__ == "__main__":
    verifier = Verifier()
    pagt_pov_2 = get_pov_2(verifier)

    language_server = LanguageServer()
    nvwa = NvWa(language_server, verifier)

    test_pov_1(verifier, nvwa)
    test_pov_2(verifier, nvwa)

    language_server = LanguageServer()
    nvwa = NvWa(language_server, verifier)
    test_multi_thread(verifier, nvwa)
