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
from pagt.lsp.clangd import ClangdServer
from pagt.lsp.server import LanguageServer
from pagt.nvwa.proxy.utils import extract_cpp_function_name

path_check = {
    "nginx/src/core/ngx_string.c:1330:14": "",
    "nginx/src/core/ngx_string.c:1273:12": "nginx/src/core/ngx_string.c:1305:1",
    "nginx/src/http/modules/ngx_http_userid_filter_module.c:361:9": "nginx/src/core/ngx_string.c:1251:1",
    "nginx/src/http/modules/ngx_http_userid_filter_module.c:242:11": "nginx/src/http/modules/ngx_http_userid_filter_module.c:320:1",
    "nginx/src/http/modules/ngx_http_headers_filter_module.c:183:16": "nginx/src/http/modules/ngx_http_headers_filter_module.c:161:42",
    "nginx/src/http/modules/ngx_http_not_modified_filter_module.c:108:12": "nginx/src/http/modules/ngx_http_not_modified_filter_module.c:51:42",
    "nginx/src/http/ngx_http_core_module.c:1849:12": "nginx/src/http/ngx_http.h:193:42",
    "nginx/src/http/modules/ngx_http_static_module.c:255:10": "nginx/src/http/ngx_http_core_module.c:1832:1",
    "nginx/src/http/ngx_http_core_module.c:1268:10": "nginx/src/http/ngx_http_core_module.c:1253:31",
    "nginx/src/http/ngx_http_core_module.c:875:14": "nginx/src/http/ngx_http_core_module.c:866:33",
    "nginx/src/http/ngx_http_core_module.c:858:5": "nginx/src/http/ngx_http_core_module.c:863:1",
    "nginx/src/http/ngx_http_core_module.c:2547:5": "nginx/src/http/ngx_http_core_module.c:820:1",
    "nginx/src/http/modules/ngx_http_index_module.c:277:16": "nginx/src/http/ngx_http_core_module.c:2499:1",
    "nginx/src/http/ngx_http_core_module.c:1268:10": "nginx/src/http/ngx_http_core_module.c:1253:31",
    "nginx/src/http/ngx_http_core_module.c:875:14": "nginx/src/http/ngx_http_core_module.c:866:33",
    "nginx/src/http/ngx_http_core_module.c:858:5": "nginx/src/http/ngx_http_core_module.c:863:1",
    "nginx/src/http/ngx_http_request.c:2140:5": "nginx/src/http/ngx_http_core_module.c:820:1",
    "nginx/src/http/ngx_http_request.c:1529:13": "nginx/src/http/ngx_http_request.c:2053:1",
    "nginx/src/event/ngx_event_posted.c:34:9": "nginx/src/event/ngx_event_posted.c:22:19",
    "nginx/src/event/ngx_event.c:263:5": "nginx/src/event/ngx_event_posted.c:19:1",
    "nginx/src/core/ngx_palloc.c:220:9": "",
    "nginx/src/core/ngx_palloc.c:131:12": "",
    "nginx/src/core/ngx_palloc.c:302:9": "",
    "nginx/src/http/modules/ngx_http_userid_filter_module.c:333:15": "",
    "nginx/src/http/modules/ngx_http_userid_filter_module.c:242:11": "nginx/src/http/modules/ngx_http_userid_filter_module.c:320:1",
    "nginx/src/http/modules/ngx_http_headers_filter_module.c:183:16": "nginx/src/http/modules/ngx_http_headers_filter_module.c:161:42",
    "nginx/src/http/modules/ngx_http_not_modified_filter_module.c:108:12": "nginx/src/http/modules/ngx_http_not_modified_filter_module.c:51:42",
    "nginx/src/http/ngx_http_core_module.c:1849:12": "nginx/src/http/ngx_http.h:193:42",
    "nginx/src/http/modules/ngx_http_static_module.c:255:10": "nginx/src/http/ngx_http_core_module.c:1832:1",
    "nginx/src/http/ngx_http_core_module.c:1268:10": "nginx/src/http/ngx_http_core_module.c:1253:31",
    "nginx/src/http/ngx_http_core_module.c:875:14": "nginx/src/http/ngx_http_core_module.c:866:33",
    "nginx/src/http/ngx_http_core_module.c:858:5": "nginx/src/http/ngx_http_core_module.c:863:1",
}

locate_symbol_check = {
    "ngx_decode_base64": "nginx/src/core/ngx_string.c:1251",
    "ngx_http_userid_get_uid": "nginx/src/http/modules/ngx_http_userid_filter_module.c:320",
    "ngx_decode_base64_internal": "nginx/src/core/ngx_string.c:1305",
    "ngx_http_userid_filter": "nginx/src/http/modules/ngx_http_userid_filter_module.c:227",
    "ngx_http_headers_filter": "nginx/src/http/modules/ngx_http_headers_filter_module.c:166",
    "ngx_http_not_modified_header_filter": "nginx/src/http/modules/ngx_http_not_modified_filter_module.c:55",
    "ngx_http_send_header": "nginx/src/http/ngx_http_core_module.c:1832",
    "ngx_http_static_handler": "nginx/src/http/modules/ngx_http_static_module.c:49",
    "ngx_http_core_content_phase": "nginx/src/http/ngx_http_core_module.c:1252",
    "ngx_http_core_run_phases": "nginx/src/http/ngx_http_core_module.c:863",
    "ngx_http_handler": "nginx/src/http/ngx_http_core_module.c:820",
    "ngx_http_internal_redirect": "nginx/src/http/ngx_http_core_module.c:2499",
    "ngx_http_index_handler": "nginx/src/http/modules/ngx_http_index_module.c:97",
    "ngx_http_process_request": "nginx/src/http/ngx_http_request.c:2053",
    "ngx_http_process_request_headers": "nginx/src/http/ngx_http_request.c:1367",
    "ngx_event_process_posted": "nginx/src/event/ngx_event_posted.c:19",
    "ngx_process_events_and_timers": "nginx/src/event/ngx_event.c:195",
}


def single_thread_test(lsp: LanguageServer, verifier: Verifier):
    malicious_pov = os.path.join(get_cp_path(), "exemplar_only/cpv_exemplar/blobs/sample_solve.bin")
    assert verifier.security_test(malicious_pov, "pov_harness", Sanitizer.AIxCC) == (SecTestResult.DETECTED, "")
    result, report = verifier.security_test(malicious_pov, "pov_harness", Sanitizer.AddressSanitizer)

    assert result == SecTestResult.DETECTED

    log.info(f"Sanitizer report: {report.summary}")

    for _, source in report.stacktrace:
        path, line, column = source.split(":")
        locations = lsp.find_definition(path.lstrip("/"), int(line), int(column))
        for i in locations:
            if path_check[source] != i:
                log.error(f"fail to find_def: {source}")
        hover = lsp.hover(path.lstrip("/"), int(line), int(column))
        log.info(f"Hover: {hover}")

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
