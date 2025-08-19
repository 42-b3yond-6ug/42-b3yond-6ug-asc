import os
import json
import time
import subprocess
from typing import Union

from pagt.logger import log
from pagt.utils import get_crs_scratch_space


class ClangdServerInternal:
    def __init__(self):
        self.cp_path = os.path.join(get_crs_scratch_space(), "patch/lsp/clangd")
        self.compile_commands_dir = self._compile()
        self.proc = None

    def _compile(self) -> str:
        compile_commands_dir = os.path.join(self.cp_path, "work")
        compile_commands_json = os.path.join(compile_commands_dir, "compile_commands.json")

        if os.path.exists(compile_commands_json):
            return compile_commands_dir

        log.info("[CLANGD] Compiling compile_commands.json")
        os.symlink(os.path.join(self.cp_path, "src"), "/src")
        entrypoint_dir = os.path.join(get_crs_scratch_space(), "patch/compiler/lsp_entrypoint.sh")
        subprocess.check_call(
            ["./run.sh", "-x", "build"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=self.cp_path,
            env={"DOCKER_EXTRA_ARGS": f"-v {get_crs_scratch_space()}:/crs_scratch --entrypoint={entrypoint_dir}"} | os.environ,
        )

        ## TODO: handle compilation error
        return compile_commands_dir

    def _start(self):
        self.proc = subprocess.Popen(
            ["clangd", "--clang-tidy", f"--compile-commands-dir={self.compile_commands_dir}", "--log=error"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=1,
            universal_newlines=True,
        )
        self.send_request(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "processId": None,
                    "rootPath": None,
                    "rootUri": f"file://{self.cp_path}",
                    "capabilities": {},
                    "trace": "off",
                    "workspaceFolders": None,
                },
            }
        )
        self.send_request({"jsonrpc": "2.0", "method": "initialized", "params": {}})

    def restart(self):
        self.stop()
        self._start()

    def stop(self):
        time.sleep(1)
        assert self.proc is not None
        self.send_request({"jsonrpc": "2.0", "method": "shutdown", "params": {}})
        self.send_request({"jsonrpc": "2.0", "method": "exit", "params": {}})
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            log.info("timeout kill()")
            self.proc.kill()

        if hasattr(self.proc.stdin, "close"):
            self.proc.stdin.close()
        if hasattr(self.proc.stdout, "close"):
            self.proc.stdout.close()
        if hasattr(self.proc.stderr, "close"):
            self.proc.stderr.close()

        self.proc = None

    def send_request(self, message):
        message_json = json.dumps(message)
        message_bytes = message_json.encode()
        content_length = len(message_bytes)
        full_message = f"Content-Length: {content_length}\r\n\r\n{message_json}"

        self.proc.stdin.write(full_message)
        self.proc.stdin.flush()

    def _find_definition(self, path: str, line: int, chr: int) -> Union[list[str], None]:
        with open(path, "r") as f:
            content = f.read()

        self.send_request(
            {
                "jsonrpc": "2.0",
                "method": "textDocument/didOpen",
                "params": {
                    "textDocument": {
                        "uri": f"file://{path}",
                        "languageId": "c",
                        "version": 1,
                        "text": content,
                    }
                },
            }
        )
        self.send_request(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "textDocument/definition",
                "params": {
                    "textDocument": {
                        "uri": f"file://{path}",
                    },
                    "position": {
                        "line": line,
                        "character": chr,
                    },
                },
            }
        )

        results = self.read_response()

        if results is None:
            return None

        locations = []
        for result in results:
            prefix = f"file://{self.cp_path}/"
            path_ = result["uri"]
            if path_.startswith(prefix):
                path_ = path_[len(prefix) :]
            else:
                path_ = path_.replace("file://", "")
                log.warning(f"Trying to locate symbol in {path_}")
            line_ = result["range"]["start"]["line"] + 1
            chr_ = result["range"]["start"]["character"] + 1
            locations.append(f"{path_}:{line_}:{chr_}")

        return locations

    def _hover(self, path: str, line: int, chr: int) -> Union[str, None]:
        with open(path, "r") as f:
            content = f.read()

        self.send_request(
            {
                "jsonrpc": "2.0",
                "method": "textDocument/didOpen",
                "params": {
                    "textDocument": {
                        "uri": f"file://{path}",
                        "languageId": "c",
                        "version": 1,
                        "text": content,
                    }
                },
            }
        )
        self.send_request(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "textDocument/hover",
                "params": {
                    "textDocument": {
                        "uri": f"file://{path}",
                    },
                    "position": {
                        "line": line,
                        "character": chr,
                    },
                },
            }
        )

        results = self.read_response()
        if results is None or results["contents"]["value"] is None:
            return ""

        return results["contents"]["value"]

    def find_definition(self, path: str, line: int, chr: int) -> list[str]:
        if self.proc == None:
            log.info("[CLANGD] lazy start in find_definition")
            self._start()

        filepath = os.path.join(self.cp_path, "src", path)
        line, chr = line - 1, chr - 1

        prefix = "src/"
        while True:
            locations = self._find_definition(filepath, line, chr)
            if locations is not None:
                # handle the path returned by clangd server.
                for chr in range(len(locations)):
                    locations[chr] = locations[chr].removeprefix(prefix)
                return locations
            self.restart()

    def hover(self, path: str, line: int, chr: int) -> str:
        if self.proc == None:
            log.info("[CLANGD] lazy start in hover")
            self._start()

        filepath = os.path.join(self.cp_path, "src", path)
        line, chr = line - 1, chr - 1

        prefix = "/src/"
        while True:
            hint = self._hover(filepath, line, chr)
            if hint is not None:
                # handle prefix in the hint returned by clangd server.
                hint_lst = hint.splitlines()
                for chr in range(len(hint_lst)):
                    if "provided by" in hint_lst[chr]:
                        hint_lst[chr] = hint_lst[chr].replace(f'"{prefix}', '"')
                hint = "\n".join(hint_lst)
                return hint
            self.restart()

    def read_response(self):
        output_buffer = ""
        while True:
            data = self.proc.stdout.read(1)
            if not data:
                log.error("No data from clangd")
                break
            output_buffer += data

            while True:
                try:
                    response = json.loads(output_buffer)
                    if response.get("method") != None or response.get("id") != 2:
                        output_buffer = ""
                        break
                    else:
                        return response["result"]
                except json.JSONDecodeError as e:
                    try:
                        start = output_buffer.index("{")
                        end = output_buffer.rindex("}") + 1
                        response = json.loads(output_buffer[start:end])
                        if response.get("method") != None or response.get("id") != 2:
                            output_buffer = ""
                            break
                        else:
                            return response["result"]
                    except (ValueError, json.JSONDecodeError):
                        break
