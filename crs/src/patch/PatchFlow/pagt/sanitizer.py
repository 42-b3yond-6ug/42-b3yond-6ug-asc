from enum import StrEnum


class Sanitizer(StrEnum):
    AIxCC = "aixcc"
    AddressSanitizer = "asan"
    UndefinedBehaviorSanitizer = "ubsan"
    MemorySanitizer = "msan"
    KernelAddressSanitizer = "kasan"
    JazzerSanitizer = "jazzer"
