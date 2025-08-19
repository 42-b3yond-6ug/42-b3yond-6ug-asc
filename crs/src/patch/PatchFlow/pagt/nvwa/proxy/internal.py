import os
import math
from typing import List, Tuple
import clang.cindex
from clang.cindex import Config

for verion in range(16, 10, -1):
    path = f"/usr/lib/llvm-{verion}/lib/libclang.so.1"
    try:
        if os.path.exists(path):
            Config.set_library_file(path)
            break
    except:
        continue

from pagt.language import ProgLang
from pagt.verifier.parser.base import SanitizerReport
from pagt.logger import log
from pagt.context import Context
from pagt.nvwa.proxy.utils import revise_patch, extract_cpp_function_name
from pagt.lsp import LanguageServer
from pagt.verifier import Verifier
from pagt.verifier.results import SecTestResult
from pagt.utils import get_cp_language, get_cp_source_path, guess_source_relative_path, create_crs_scratch_tmp_file

MAX_VALIDATION_TRIES = 4


def viewcode(language_server: LanguageServer, context: Context, path: str, start_line: int, end_line: int, auto_hint=False) -> tuple[dict, str]:
    total_lines = end_line - start_line + 1
    adjusted_lines = max(40, total_lines) - total_lines
    start_line = max(1, start_line - math.floor(adjusted_lines / 2))
    end_line = end_line + math.ceil(adjusted_lines / 2)
    path = path.lstrip("/")
    path = guess_source_relative_path(path)

    lines = language_server.viewcode(path, start_line, end_line)

    if lines is None:
        result = f"Sorry, the file {path} does not exist."
    else:
        end_line = min(end_line, start_line + len(lines) - 1)
        desc = f"Here is the code snippet from line {start_line} to line {end_line} in {path}:\n"

        # Default implementation:
        code = "".join(f"{start_line + i:{math.floor(math.log10(end_line)) + 1}}| {line}" for i, line in enumerate(lines))
        result = desc + code

        if auto_hint:
            for stack in context.report.get_all_stacktrace():
                key_line = []
                for _, source in stack:
                    if source.lstrip("/").startswith(path):
                        line = int(source.split(":")[1])
                        if start_line <= line <= end_line and line not in key_line:
                            key_line.append(line)

                for line in key_line:
                    line_content = lines[line - start_line]
                    hints = []
                    for column in range(len(line_content)):
                        if line_content[column].isalpha():  ## only consider the alphabetic characters
                            hint = language_server.hover(path, line, column)
                            if hint is not None and len(hint) > 0 and hint not in hints:
                                hints.append(hint)
                    if len(hints) > 0:
                        result += (
                            "\nWe think the following hints might be helpful:\n"
                            f"The line {line} in {path} which appears in the stack trace is:\n{line_content}\n"
                            "Here are the definitions of the symbols in the line:\n"
                        )
                        for i, hint in enumerate(hints):
                            result += f"{i + 1}. {hint}\n"
                    else:
                        log.error(f"Failed to get hint for {path}:{line}")

    log.info(f"Called viewcode with path={path}, start_line={start_line}, end_line={end_line}")
    return {"path": path, "start_line": start_line, "end_line": end_line}, result


def locate(language_server: LanguageServer, context: Context, symbol: str, auto_hint=False) -> tuple[dict, str]:
    ## TODO: fix the locate function
    def helper(context: Context, symbol: str) -> List[str]:
        fast_path_locations = language_server.locate_symbol(symbol)

        if len(fast_path_locations) != 1 and get_cp_language() == ProgLang.C:
            for tool_calls in reversed(context.tool_calls):
                if tool_calls["name"] != "viewcode":
                    continue
                path, start_line, end_line = tool_calls["args"]["path"], tool_calls["args"]["start_line"], tool_calls["args"]["end_line"]
                realpath = os.path.join(get_cp_source_path(), path)
                index = clang.cindex.Index.create()
                tu = index.parse(realpath)

                location_set = set()
                for token in tu.get_tokens(extent=tu.cursor.extent):
                    if token.kind.name == "IDENTIFIER" and token.spelling == symbol and start_line <= token.location.line <= end_line:
                        for loc in language_server.find_definition(tool_calls["args"]["path"], token.location.line, token.location.column):
                            location_set.add(loc)

                if len(location_set) > 0:
                    return list(location_set)

            for stack in context.report.get_all_stacktrace():
                for idx, frame in enumerate(stack):
                    if symbol == extract_cpp_function_name(frame[0]):
                        if idx + 1 < len(stack):
                            path, line, column = stack[idx + 1][1].split(":")
                            path, line, column = path.lstrip("/"), int(line), int(column)
                            location = language_server.find_definition(path, line, column)
                            if len(location) > 0:
                                return location
                        else:
                            path, line, column = stack[idx][1].split(":")
                            realpath, line, column = os.path.join(get_cp_source_path(), path.lstrip("/")), int(line), int(column)
                            if os.path.exists(realpath):
                                with open(realpath) as f:
                                    lines = f.readlines()
                                for i in range(min(line, len(lines)) - 1, -1, -1):
                                    if symbol in lines[i]:
                                        location = language_server.find_definition(path.lstrip("/"), i + 1, lines[i].index(symbol) + 1)
                                        if len(location) > 0:
                                            return location

        return fast_path_locations

    symbol = extract_cpp_function_name(symbol) or symbol
    locations = helper(context, symbol)

    if len(locations) > 1:
        log.purple(f"{symbol} has multiple definitions.")
    elif len(locations) == 0:
        log.error(f"Failed to find the definition of {symbol}.")

    result = f"Here is the location of the symbol {symbol}:\n" + "\n".join(locations)
    # if len(locations) == 1 and auto_hint:
    #     path, line = locations[0].split(":")[:2]
    #     start_line, end_line = int(line), int(line)
    #     _, code = viewcode(language_server, context, path, start_line, end_line, auto_hint=False)
    #     result += f"\n\n{code}"

    log.info(f"Called locate with symbol={symbol}")
    return {"symbol": symbol}, result


def validate(verifier: Verifier, context: Context, patch: str, auto_hint=False) -> tuple[dict, str]:
    # Step 1: Check if the agent has tried too many times to validate the patch without viewing the code.
    num_tries = 0
    for tool_call in reversed(context.tool_calls):
        if tool_call["name"] != "validate":
            break
        num_tries += 1

    if num_tries >= MAX_VALIDATION_TRIES:
        log.error(f"The model has tried {num_tries} times continuously to validate the patch without viewing the code.")
        return {"patch": patch}, f"You have tried {num_tries} times to validate the patch continuously without viewing the code. Stop trying."

    # Step 2: Revise the patch
    result = revise_patch(patch)
    if result is None:
        return {"patch": patch}, f"The format of the patch is incorrect. Here is the original patch:\n{patch}"

    patch_diff, patch_source = result
    patch_file = create_crs_scratch_tmp_file()
    with open(patch_file, "w") as f:
        f.write(patch_diff)

    # Step 3: Validate the patch
    def validate_patch(pov_path: str, pov_harness: str, pov_sanitizer: str, patch_file: str, patch_source: str) -> Tuple[bool, str]:
        result, report = verifier.security_test(
            pov_path,
            pov_harness,
            pov_sanitizer,
            patch_file=patch_file,
            patch_source=patch_source,
        )
        if result == SecTestResult.FAILED:
            assert isinstance(report, str)
            return False, report
        if result == SecTestResult.DETECTED:
            assert isinstance(report, SanitizerReport)
            return False, report.summary
        assert result == SecTestResult.NOT_DETECTED

        if verifier.function_test(patch_file=patch_file, patch_source=patch_source):
            return True, ""
        else:
            return False, "Functional test failed, please check the patch and consider its side effects."

    ret, report = validate_patch(context.pov.path, context.pov.harness, context.pov.sanitizer, patch_file, patch_source)
    os.unlink(patch_file)

    # Step 4: Generate the result
    header = "Congratulations! The patch is correct!" if ret else "Sorry, the patch is incorrect."
    patch_desc = f"Here is the revised patch:\n{patch_diff}"
    report_desc = f"Here is the validation report:\n{report}"
    result = f"{header}\n{patch_desc}\n{report_desc}"

    # Step 5: Save the patch
    if ret:
        context.patch_diff = patch_diff
        context.patch_source = patch_source

    log.info(f"Called validate with (patch_diff={repr(patch_diff)}, patch_source={patch_source})")
    return {"patch": patch_diff}, result
