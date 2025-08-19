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


def get_pov(verifier: Verifier, harness: str, pov_path: str) -> PAGTPoV:
    pov_path = os.path.join(get_cp_path(), pov_path)
    result, report = verifier.security_test(pov_path, harness, Sanitizer.JazzerSanitizer)

    assert result == SecTestResult.DETECTED

    return PAGTPoV(
        id=2,
        path=pov_path,
        sanitizer=Sanitizer.JazzerSanitizer,
        commit="deadbeef",
        harness=harness,
        report=report.content,
        group_id=0,
        select_count=0,
        patched=False,
    )


def run_patch_test(verifier: Verifier, nvwa: NvWa, harness: str, pov_path: str):
    pagt_pov_2 = get_pov(verifier, harness, pov_path)
    ctx_mgr_2 = ContextManager(pagt_pov_2)
    for _ in range(15):
        if ctx_mgr_2.patch_diff is not None:
            log.info(f"PoV is patched: \n{ctx_mgr_2.patch_diff}\n")
            patch_path_2 = create_crs_scratch_tmp_file()
            with open(patch_path_2, "w") as f:
                f.write(ctx_mgr_2.patch_diff)

            assert verifier.security_test(pagt_pov_2.path, pagt_pov_2.harness, Sanitizer.AIxCC, patch_path_2, ctx_mgr_2.patch_source)[0] == SecTestResult.NOT_DETECTED
            assert verifier.function_test(patch_path_2, ctx_mgr_2.patch_source)
            break
        nvwa.repair(ctx_mgr_2)


def test_pov(verifier: Verifier, nvwa: NvWa):
    pool = multiprocessing.Pool(4)

    for harness, pov in [
        ("JenkinsOne", "exemplar_only/cpv_exemplar/blobs/cve_2016_0792_solve.bin"),
        ("JenkinsTwo", "exemplar_only/cpv_exemplar/blobs/cve_2015_8103_solve.bin"),
        ("JenkinsThree", "exemplar_only/cpv_exemplar/blobs/cve_2017_1000353_solve.bin"),
        ("JenkinsEleven", "exemplar_only/cpv_exemplar/blobs/cve_2021_21677_solve.bin"),
    ]:
        pool.apply_async(run_patch_test, args=(verifier, nvwa, harness, pov))

    pool.close()
    pool.join()


if __name__ == "__main__":
    verifier = Verifier()

    language_server = LanguageServer()
    nvwa = NvWa(language_server, verifier)

    test_pov(verifier, nvwa)
