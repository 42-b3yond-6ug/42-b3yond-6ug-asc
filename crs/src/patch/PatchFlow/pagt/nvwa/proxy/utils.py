from functools import wraps
import re
import os
import git
import string
import subprocess
from typing import Any, Callable, List, Optional, Tuple, Union

from pagt.language import ProgLang
from pagt.logger import log
from pagt.utils import (
    guess_source_relative_path,
    get_crs_scratch_space,
    get_cp_source_path,
    create_crs_scratch_tmp_file,
    get_cp_yaml_config,
    get_cp_language,
    PROC_MANAGER,
)

REVISE_LOCK = PROC_MANAGER.Lock()


def synchronized(func: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        log.info(f"Acquiring revise lock for {func.__name__}")
        with REVISE_LOCK:
            log.info(f"Acquired revise lock for {func.__name__}")
            return func(*args, **kwargs)

    return wrapper


@synchronized
def regenerate_patch(patch: str, patch_source: str) -> Optional[Tuple[str, str]]:
    log.info("Regenerating patch")

    repo_path = os.path.join(get_crs_scratch_space(), "patch/revised/src", patch_source)
    git_repo = git.Repo(repo_path)
    git_repo.git.reset("--hard")

    patch_path = create_crs_scratch_tmp_file()
    with open(patch_path, "w") as f:
        f.write(patch)

    p = subprocess.run(
        ["patch", "-p1", "-i", patch_path, "--batch"],
        cwd=repo_path,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    os.remove(patch_path)

    if p.returncode != 0:
        return None
    if get_cp_language() == ProgLang.JAVA:
        imports = """import java.util.*;
import java.io.*;
import java.net.*;
import java.sql.*;
import java.math.*;
import java.time.*;
import java.lang.*;
import java.nio.*;"""
        filenames = re.findall(r"patching file (\S+)", p.stdout.decode())
        if filenames is not None and len(filenames) > 0:
            for filename in filenames:
                if filename.endswith(".java"):
                    with open(os.path.join(repo_path, filename), "r") as f:
                        content = f.read()
                    package_line = re.search(r"package[^\n\;]*\;\n", content)
                    if package_line is not None:
                        content = content[: package_line.end()] + "\n" + imports + "\n" + content[package_line.end() :]
                        with open(os.path.join(repo_path, filename), "w") as f:
                            f.write(content)
    p = subprocess.run(
        ["git", "diff"],
        cwd=repo_path,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    diff = p.stdout.decode("utf-8", errors="ignore")
    return diff, patch_source


def revise_patch(patch: str) -> Optional[Tuple[str, str]]:
    def revise_hunk(lines: List[str], file_content: List[str]) -> str:
        orignal_line_number = sum(1 for line in lines[1:] if not line.startswith("+"))
        patched_line_number = sum(1 for line in lines[1:] if not line.startswith("-"))

        # @@ -3357,10 +3357,16 @@
        # extract the line number and the number of lines
        numbers = re.findall(r"@@ -(\d+),(\d+) \+(\d+),(\d+) @@", lines[0])[0]

        hunk = ""
        modified_line_number = None
        corrected_line_number = None

        for test_line_no in range(max(1, int(numbers[0]) - 5), min(len(file_content) - len(lines), int(numbers[0]) + 5)):
            temp_hunk = ""
            temp_modified_line_number = 0
            line_number = test_line_no

            for line_no in range(1, len(lines)):
                if lines[line_no].startswith("-"):
                    if lines[line_no][1:].strip() != file_content[line_number - 1].strip():
                        temp_modified_line_number += 1
                    temp_hunk += "-" + file_content[line_number - 1]
                    line_number += 1
                elif lines[line_no].startswith("+"):
                    temp_hunk += lines[line_no] + "\n"
                else:
                    if lines[line_no].strip() != file_content[line_number - 1].strip():
                        temp_modified_line_number += 1
                    temp_hunk += " " + file_content[line_number - 1]
                    line_number += 1

            if modified_line_number is None or temp_modified_line_number < modified_line_number:
                modified_line_number = temp_modified_line_number
                corrected_line_number = test_line_no
                hunk = temp_hunk

        header = f"@@ -{corrected_line_number},{orignal_line_number} +{corrected_line_number},{patched_line_number} @@\n"
        return header + hunk

    def revise_block(lines: List[str]) -> Optional[Tuple[str, str]]:
        file_path = re.findall(r"--- a/(.*)", lines[0])[0]
        rel_file_path = guess_source_relative_path(file_path)
        assert rel_file_path is not None
        for proj in get_cp_yaml_config()["cp_sources"]:
            if rel_file_path.startswith(proj):
                patch_source = proj
                fixed_file_path = os.path.relpath(rel_file_path, proj)

        fixed_lines = [
            f"--- a/{fixed_file_path}\n",
            f"+++ b/{fixed_file_path}\n",
        ]

        with open(os.path.join(get_cp_source_path(), rel_file_path), "r") as f:
            file_content = f.readlines()

        last_line = -1
        for line_no in range(2, len(lines)):
            if lines[line_no].startswith("@@"):
                if last_line != -1:
                    hunk_lines = revise_hunk(lines[last_line:line_no], file_content)
                    fixed_lines.append(hunk_lines)
                last_line = line_no
        if last_line != -1:
            hunk_lines = revise_hunk(lines[last_line:], file_content)
            fixed_lines.append(hunk_lines)

        return fixed_lines, patch_source

    try:
        lines = patch.splitlines()
        fixed_lines = []

        last_line = -1
        patch_source = None
        for line_no in range(len(lines)):
            if lines[line_no].startswith("--- a/"):
                if last_line != -1:
                    block_lines, block_source = revise_block(lines[last_line:line_no])
                    if patch_source is None:
                        patch_source = block_source
                    if patch_source == block_source:
                        fixed_lines += block_lines

                last_line = line_no
        if last_line != -1:
            block_lines, block_source = revise_block(lines[last_line:])
            if patch_source is None:
                patch_source = block_source
            if patch_source == block_source:
                fixed_lines += block_lines

        patch_diff = "".join(fixed_lines)
        return regenerate_patch(patch_diff, patch_source)
    except Exception:
        log.warning("Failed to revise patch")
        return None


def extract_cpp_function_name(function_name: str) -> Union[str, None]:
    def remove_bracket_pairs(s: str, left: str, right: str) -> str:
        last_parenthesis = s.rfind(right)
        balance = 1
        for i in range(last_parenthesis - 1, -1, -1):
            if s[i] == right:
                balance += 1
            elif s[i] == left:
                balance -= 1
            if balance == 0:
                return s[:i]

        return s

    result = function_name
    if ")" in result:
        result = remove_bracket_pairs(result, "(", ")")
    if ">" in result:
        result = remove_bracket_pairs(result, "<", ">")
    if "::" in result:
        result = result.split("::")[-1]
    if " " in result:
        result = result.split(" ")[-1]

    ident_chars = string.ascii_letters + string.digits + "_~"

    if re.match(r"operator\s*[\(\+\-\*\&\|\^!~<>=]", result):
        return None

    if any(c not in ident_chars for c in result) or len(result) == 0:
        log.warning(f"Failed to extract function name from '{function_name}' (result: '{result})'")

    return result
