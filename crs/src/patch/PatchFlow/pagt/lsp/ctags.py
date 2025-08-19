import os
import subprocess
from typing import List

from pagt.logger import log
from pagt.lsp.base import BaseServer
from pagt.language import ProgLang

from pagt.utils import get_crs_scratch_space


class CtagsServer(BaseServer):
    def __init__(self):
        super().__init__()
        self.cp_path = os.path.join(get_crs_scratch_space(), "patch/lsp/ctags")
        self.tag_file = self._compile()
        self.symbol_map = {}

        with open(self.tag_file, "rb") as f:
            for line in f.readlines():
                if text := line.decode("utf-8", errors="ignore"):
                    if text.startswith("!_TAG_"):
                        continue
                    symbol, path, line_info = text.split(';"')[0].split("\t")
                    path = path.removeprefix("src/")
                    if symbol not in self.symbol_map:
                        self.symbol_map[symbol] = []
                    self.symbol_map[symbol].append(f"{path}:{line_info}")
                else:
                    log.warning(f"Failed to decode line {line}")

    @classmethod
    def supported_languages(cls) -> List[ProgLang]:
        return [ProgLang.C, ProgLang.JAVA]

    def _compile(self):
        tag_file = os.path.join(self.cp_path, "tags")

        if not os.path.exists(tag_file):
            subprocess.run(
                ["ctags", "--excmd=number", "--exclude=Makefile", "-f", tag_file, "-R"],
                cwd=self.cp_path,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        return tag_file

    def locate_symbol(self, symbol: str) -> List[str]:
        return self.symbol_map.get(symbol, [])
