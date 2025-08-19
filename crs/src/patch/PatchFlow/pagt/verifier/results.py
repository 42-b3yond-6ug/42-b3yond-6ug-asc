from enum import Enum


class SecTestResult(Enum):
    FAILED = 0
    DETECTED = 1
    NOT_DETECTED = 2
