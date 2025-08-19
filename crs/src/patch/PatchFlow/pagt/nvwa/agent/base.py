import openai
import httpx
import traceback

from abc import ABC, abstractmethod
from pagt.context import ContextManager
from pagt.logger import log


class BaseAgent(ABC):
    def __init__(self, ctx_mgr: ContextManager):
        self.ctx_mgr: ContextManager = ctx_mgr

    @abstractmethod
    def _apply(self):
        pass

    def apply(self):
        try:
            self._apply()
        except openai.APIError as e:
            log.error(f"OpenAI API error: {e}")
            log.error(traceback.format_exc())
        except httpx.RemoteProtocolError as e:
            log.error(f"HTTPX error: {e}")
            log.error(traceback.format_exc())
        except Exception as e:
            log.error(f"Unknown Error: {e}")
            log.error(traceback.format_exc())
