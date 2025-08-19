from typing import List
from pagt.language import ProgLang


class BaseServer:
    def __init__(self):
        pass

    def stop(self):
        pass

    @classmethod
    def supported_languages(cls) -> List[ProgLang]:
        return []
