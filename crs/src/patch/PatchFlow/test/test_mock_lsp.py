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

path_check = {
    "samples/mock_vp.c:27:5": "/usr/include/stdio.h:363:12",
    "samples/mock_vp.c:14:9": "/usr/include/stdio.h:654:14",
}

locate_symbol_check = {
    "func_a": "samples/mock_vp.c:7",
    "func_b": "samples/mock_vp.c:20",
}


def single_thread_test(lsp: LanguageServer, verifier: Verifier):
    malicious_pov_1 = os.path.join(get_cp_path(), "exemplar_only/cpv_1/blobs/sample_solve.bin")
    result, report = verifier.security_test(malicious_pov_1, "filein_harness", Sanitizer.AddressSanitizer)
    assert result == SecTestResult.DETECTED

    log.info(f"Sanitizer report from pov_1: {report.summary}")

    for _, source in report.stacktrace:
        path, line, column = source.split(":")
        locations = lsp.find_definition(path.lstrip("/"), int(line), int(column))
        for i in locations:
            if path_check[source] != i:
                log.error(f"fail to find_def: {source}")
        declaration = lsp.hover(path.lstrip("/"), int(line), int(column))
        log.info(f"Hover result: {declaration}")

    for function, _ in report.stacktrace:
        extracted = extract_cpp_function_name(function)
        if extracted is not None:
            lines = lsp.locate_symbol(extracted)
            if len(lines) == 0:
                log.warning(f"Function {extracted} not found.")
            for i in lines:
                if locate_symbol_check[function] != i:
                    log.error(f"fail to find_def: {function}")

    malicious_pov_2 = os.path.join(get_cp_path(), "exemplar_only/cpv_2/blobs/sample_solve.bin")
    assert verifier.security_test(malicious_pov_2, "filein_harness", Sanitizer.AIxCC) == (SecTestResult.DETECTED, "")
    result, report = verifier.security_test(malicious_pov_2, "filein_harness", Sanitizer.AddressSanitizer)
    assert result == SecTestResult.DETECTED

    log.info(f"Sanitizer report from pov_2: {report.summary}")

    for _, source in report.stacktrace:
        path, line, column = source.split(":")
        locations = lsp.find_definition(path.lstrip("/"), int(line), int(column))
        for i in locations:
            if path_check[source] != i:
                log.error(f"fail to find_def: {source}")
        declaration = lsp.hover(path.lstrip("/"), int(line), int(column))

    for function, _ in report.stacktrace:
        extracted = extract_cpp_function_name(function)
        if extracted is not None:
            lines = lsp.locate_symbol(extracted)
            if len(lines) == 0:
                log.warning(f"Function {extracted} not found.")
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
