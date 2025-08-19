import multiprocessing
import random
from typing import List, Tuple
from pagt.lsp.server import LanguageServer
from pagt.verifier import Verifier
from pagt.logger import log
from pagt.context import ContextManager
from pagt.nvwa.agent.monkey import MonkeyOpenAIAgent
from pagt.utils import PROC_MANAGER


class NvWa:
    def __init__(self, language_server: LanguageServer, verifier: Verifier):
        self.language_server: LanguageServer = language_server
        self.verifier: Verifier = verifier

        self.condition: multiprocessing.Condition = PROC_MANAGER.Condition()
        self.model_slots: List[Tuple[str, multiprocessing.Lock]] = [
            ("oai-gpt-4o", PROC_MANAGER.Lock()),
            ("oai-gpt-4o", PROC_MANAGER.Lock()),
            ("oai-gpt-4o", PROC_MANAGER.Lock()),
            ("claude-3-opus", PROC_MANAGER.Lock()),
            ("claude-3-haiku", PROC_MANAGER.Lock()),
        ]

        self.arguments: List[dict] = []
        for temperature in [0, 0.5, 1]:
            for counterexample_num in [0, 3]:
                for auto_hint in [True, False]:
                    self.arguments.append(
                        {
                            "temperature": temperature,
                            "auto_hint": auto_hint,
                            "counterexample_num": counterexample_num,
                        }
                    )

    def _find_and_lock_slot(self) -> Tuple[int, str]:
        while True:
            with self.condition:
                while True:
                    i = random.randint(0, len(self.model_slots) - 1)
                    model, lock = self.model_slots[i]
                    if lock.acquire(timeout=0):
                        return i, model
                    self.condition.wait()

    def _release_slot(self, i: int):
        with self.condition:
            self.model_slots[i][1].release()
            self.condition.notify_all()

    def repair(self, ctx_mgr: ContextManager) -> None:
        log.info(f"Start to repair the PoV {repr(ctx_mgr.pov)}")
        i, model = self._find_and_lock_slot()

        try:
            argument = self.arguments[random.randint(0, len(self.arguments) - 1)]
            agent = MonkeyOpenAIAgent(
                ctx_mgr,
                self.language_server,
                self.verifier,
                model=model,
                temperature=argument["temperature"],
                auto_hint=argument["auto_hint"],
                counterexample_num=argument["counterexample_num"],
            )
            agent.apply()
        except Exception as e:
            log.error(f"Failed to generate patch: {e}")

        self._release_slot(i)
