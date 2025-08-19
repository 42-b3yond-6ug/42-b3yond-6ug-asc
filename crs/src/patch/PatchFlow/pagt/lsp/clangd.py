from typing import List, Optional, Union, Tuple

from pagt.logger import log
from pagt.language import ProgLang
from pagt.lsp.base import BaseServer

from pagt.utils import PROC_MANAGER, get_n_proc
import multiprocessing
from pagt.lsp.clangd_internal import ClangdServerInternal


class ClangdServer(BaseServer):
    def __init__(self):
        self.clangd_condition: multiprocessing.Condition = PROC_MANAGER.Condition()
        self.clangd_pool: List[Tuple[ClangdServerInternal, multiprocessing.Lock]] = [(ClangdServerInternal(), PROC_MANAGER.Lock()) for _ in range(get_n_proc())]

    @classmethod
    def supported_languages(cls) -> List[ProgLang]:
        return [ProgLang.C]

    def _find_idle_server(self) -> Tuple[int, ClangdServerInternal]:
        with self.clangd_condition:
            while True:
                for i, (server_instance, lock) in enumerate(self.clangd_pool):
                    if lock.acquire(timeout=0):
                        return i, server_instance
                self.clangd_condition.wait()

    def _free_idle_server(self, index: int) -> None:
        with self.clangd_condition:
            lock = self.clangd_pool[index][1]
            lock.release()
            self.clangd_condition.notify_all()

    def find_definition(self, path: str, line: int, column: int):
        index, server = self._find_idle_server()
        result = server.find_definition(path, line, column)
        self._free_idle_server(index)
        return result

    def hover(self, path: str, line: int, column: int) -> Optional[str]:
        index, server = self._find_idle_server()
        result = server.hover(path, line, column)
        self._free_idle_server(index)
        return result
