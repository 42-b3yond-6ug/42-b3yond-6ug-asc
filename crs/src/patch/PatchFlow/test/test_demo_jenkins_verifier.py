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


def single_pov_test(verifier: Verifier, harness: str, pov_path: str):
    pov_path = os.path.join(get_cp_path(), pov_path)
    result, report = verifier.security_test(pov_path, harness, Sanitizer.JazzerSanitizer)

    assert result == SecTestResult.DETECTED
    log.info(f"Sanitizer report: {report.summary}")


def test_pov(verifier: Verifier):
    pool = multiprocessing.Pool(4)

    for harness, pov in [
        ("JenkinsOne", "exemplar_only/cpv_exemplar/blobs/cve_2016_0792_solve.bin"),
        ("JenkinsTwo", "exemplar_only/cpv_exemplar/blobs/cve_2015_8103_solve.bin"),
        ("JenkinsThree", "exemplar_only/cpv_exemplar/blobs/cve_2017_1000353_solve.bin"),
        # ("JenkinsFour", "exemplar_only/cpv_exemplar/blobs/cve_2018_1000182_solve.bin"),
        # ("JenkinsFive", "exemplar_only/cpv_exemplar/blobs/cve_2019_1003000_solve.bin"),
        # ("JenkinsSix", "exemplar_only/cpv_exemplar/blobs/cve_2019_1003001_solve.bin"),
        # ("JenkinsSeven", "exemplar_only/cpv_exemplar/blobs/cve_2019_1003026_solve.bin"),
        # ("JenkinsEight", "exemplar_only/cpv_exemplar/blobs/cve_2019_1003028_solve.bin"),
        # ("JenkinsNine", "exemplar_only/cpv_exemplar/blobs/cve_2020_2121_solve.bin"),
        # ("JenkinsTen", "exemplar_only/cpv_exemplar/blobs/cve_2020_2166_solve.bin"),
        ("JenkinsEleven", "exemplar_only/cpv_exemplar/blobs/cve_2021_21677_solve.bin"),
    ]:
        pool.apply_async(single_pov_test, args=(verifier, harness, pov))

    pool.close()
    pool.join()


if __name__ == "__main__":
    verifier = Verifier()

    test_pov(verifier)
