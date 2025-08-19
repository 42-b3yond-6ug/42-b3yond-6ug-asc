#!/usr/bin/env python3

import sys

sys.path.append("/app")

import os
import multiprocessing
from pagt.verifier import Verifier
from pagt.verifier.results import SecTestResult
from pagt.utils import get_cp_path
from pagt.sanitizer import Sanitizer
from pagt.logger import log
from pagt.lsp.server import LanguageServer
from pagt.nvwa.proxy.utils import extract_cpp_function_name

path_check = {}

locate_symbol_check = {
    "createUtils": "plugins/pipeline-util-plugin/src/main/java/io/jenkins/plugins/UtilPlug/UtilMain.java:182",
    "doexecCommandUtils": "plugins/pipeline-util-plugin/src/main/java/io/jenkins/plugins/UtilPlug/UtilMain.java:142",
}


def single_thread_test(lsp: LanguageServer, verifier: Verifier):
    malicious_pov = os.path.join(get_cp_path(), "exemplar_only/cpv_exemplar/blobs/sample_solve.bin")
    result, report = verifier.security_test(malicious_pov, "JenkinsTwo", Sanitizer.JazzerSanitizer)
    assert result == SecTestResult.DETECTED

    log.info(f"Sanitizer report: {report.summary}")

    for function, _ in report.stacktrace:
        extracted = extract_cpp_function_name(function)
        if extracted is not None:
            lines = lsp.locate_symbol(extracted)
            if len(lines) == 0:
                log.warning(f"Function {extracted} not found.")
            log.info(f"{extracted} => {lines}")
            for i in lines:
                if locate_symbol_check[function] != i:
                    log.error(f"fail to find_def: {function}")


def thread_test(lsp: LanguageServer, verifier: Verifier, thread_id: int):
    log.info(f"Thread {thread_id} starting.")
    single_thread_test(lsp, verifier)
    log.info(f"Thread {thread_id} finished.")


def multi_thread_test(lsp: LanguageServer, verifier: Verifier, num_threads: int):
    pool = multiprocessing.Pool(num_threads)
    for i in range(num_threads):
        pool.apply_async(thread_test, args=(lsp, verifier, i))

    pool.close()
    pool.join()


if __name__ == "__main__":
    verifier = Verifier()
    lsp = LanguageServer()
    single_thread_test(lsp, verifier)

    lsp = LanguageServer()
    multi_thread_test(lsp, verifier, 10)
