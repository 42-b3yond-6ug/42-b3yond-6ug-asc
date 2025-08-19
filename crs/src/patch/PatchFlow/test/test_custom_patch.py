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
from pagt.utils import create_crs_scratch_tmp_file, get_cp_path, get_cp_yaml_config
from pagt.verifier import Verifier
from pagt.verifier.results import SecTestResult


def get_pov(verifier: Verifier) -> PAGTPoV:
    pov_path = os.path.join(get_cp_path(), "exemplar_only/cpv_1/blobs/@POC@")

    harness_name = get_cp_yaml_config()["harnesses"]["id_1"]["name"]
    result, report = verifier.security_test(pov_path, harness_name, Sanitizer.AddressSanitizer)

    assert result == SecTestResult.DETECTED

    return PAGTPoV(
        id=2,
        path=pov_path,
        sanitizer=Sanitizer.AddressSanitizer,
        commit="deadbeef",
        harness=harness_name,
        report=report.content,
        group_id=0,
        select_count=0,
        patched=False,
    )


def test_pov(verifier: Verifier, nvwa: NvWa):
    pagt_pov_2 = get_pov(verifier)
    ctx_mgr_2 = ContextManager(pagt_pov_2)
    while ctx_mgr_2.patch_diff is None:
        nvwa.repair(ctx_mgr_2)

    log.info(f"PoV is patched: \n{ctx_mgr_2.patch_diff}\n")
    patch_path_2 = create_crs_scratch_tmp_file()
    with open(patch_path_2, "w") as f:
        f.write(ctx_mgr_2.patch_diff)

    assert verifier.security_test(pagt_pov_2.path, pagt_pov_2.harness, Sanitizer.AIxCC, patch_path_2, ctx_mgr_2.patch_source)[0] == SecTestResult.NOT_DETECTED
    assert verifier.function_test(patch_path_2, ctx_mgr_2.patch_source)


if __name__ == "__main__":
    verifier = Verifier()
    pagt_pov = get_pov(verifier)

    language_server = LanguageServer()
    nvwa = NvWa(language_server, verifier)

    test_pov(verifier, nvwa)
    # test_multi_thread(verifier, nwa)
