import os
from typing import List, Optional, Union
from pagt.utils import get_cp_source_path, get_cp_language
from pagt.lsp.base import BaseServer
from pagt.lsp.clangd import ClangdServer
from pagt.lsp.ctags import CtagsServer


class LanguageServer:
    def __init__(self) -> None:
        self.servers = []
        for cls in [CtagsServer, ClangdServer]:
            if get_cp_language() in cls.supported_languages():
                self.servers.append(cls())

    def _find_backend(self, interface: str) -> Optional[BaseServer]:
        for server in self.servers:
            if hasattr(server, interface):
                return server
        return None

    def viewcode(self, path: str, start_line: int, end_line: int) -> Union[List[str], None]:
        real_path = os.path.join(get_cp_source_path(), path)
        if os.path.exists(real_path):
            with open(real_path, "r") as f:
                lines = f.readlines()
                begin = max(0, start_line - 1)
                end = min(len(lines), end_line)
                return lines[begin:end]
        else:
            return None

    def hover(self, path: str, line: int, column: int) -> Optional[str]:
        server = self._find_backend(self.hover.__name__)
        if server is not None:
            return server.hover(path, line, column)

    def locate_symbol(self, symbol: str) -> List[str]:
        server = self._find_backend(self.locate_symbol.__name__)
        if server is None:
            return []
        else:
            return server.locate_symbol(symbol)

    def find_definition(self, path: str, line: int, column: int) -> List[str]:
        server = self._find_backend(self.find_definition.__name__)
        if server is None:
            return []
        else:
            return server.find_definition(path, line, column)
