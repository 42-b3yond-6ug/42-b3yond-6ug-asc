import os
import time
import json
from typing import Any, Dict, List, Union

from pagt.utils import get_crs_scratch_space
from pagt.logger import log
from pagt.db.entry import PAGTPoV
from pagt.verifier.parser import get_sanitizer_parser, SanitizerReport


class Context:
    def __init__(self, pov: PAGTPoV, report: SanitizerReport) -> None:
        self.pov = pov
        self.report = report
        self.patch_diff: Union[str, None] = None
        self.patch_source: Union[str, None] = None
        self.messages: List[Dict] = []
        self.elapsed_time: Union[float, None] = None

    def __enter__(self) -> "Context":
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.elapsed_time = time.time() - self.start_time

    @property
    def tool_calls(self) -> List[str]:
        return [message["message"] for message in self.messages if message["role"] == "tool"]

    def add_tool_call(self, name: str, args: dict, result: str) -> None:
        self.messages.append(
            {
                "role": "tool",
                "message": {
                    "name": name,
                    "args": args,
                    "result": result,
                },
            }
        )

    def add_llm_response(self, response: str) -> None:
        if len(response) > 0:
            self.messages.append(
                {
                    "role": "ai",
                    "message": response,
                }
            )

    def add_system_message(self, message: str) -> None:
        if len(message) > 0:
            self.messages.append(
                {
                    "role": "system",
                    "message": message,
                }
            )

    def add_user_message(self, message: str) -> None:
        if len(message) > 0:
            self.messages.append(
                {
                    "role": "user",
                    "message": message,
                }
            )

    def dump(self) -> Dict[str, Any]:
        return {
            "patch_diff": self.patch_diff,
            "patch_source": self.patch_source,
            "elapsed_time": self.elapsed_time,
            "messages": self.messages,
        }

    def load(self, data: Dict[str, Any]) -> None:
        self.patch_diff = data.get("patch_diff", None)
        self.patch_source = data.get("patch_source", None)
        self.elapsed_time = data.get("elapsed_time", None)
        self.messages = data.get("messages", [])


class ContextManager:
    def __init__(self, pov: PAGTPoV, ctx_data="[]") -> None:
        self.pov: PAGTPoV = pov
        self.report: SanitizerReport = get_sanitizer_parser(pov.sanitizer).parse(pov.report)

        assert pov.report == self.report.content
        self.contexts: List[Context] = []
        self.num_new_contexts = 0

        for data in json.loads(ctx_data):
            context = Context(self.pov, self.report)
            context.load(data)
            self.contexts.append(context)

    @property
    def patch_diff(self) -> Union[str, None]:
        return self.contexts[-1].patch_diff if self.contexts else None

    @property
    def patch_source(self) -> Union[str, None]:
        return self.contexts[-1].patch_source if self.contexts else None

    def new_context(self) -> Context:
        context = Context(self.pov, self.report)
        self.contexts.append(context)
        self.num_new_contexts += 1
        return context

    def get_new_contexts_data(self) -> List[Dict[str, Any]]:
        return [context.dump() for context in self.contexts[-self.num_new_contexts :]]

    @property
    def elapsed_time(self) -> float:
        return sum(context.elapsed_time for context in self.contexts if context.elapsed_time is not None)

    @property
    def count(self) -> int:
        return len(self.contexts)
