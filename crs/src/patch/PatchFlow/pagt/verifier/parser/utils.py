from pagt.sanitizer import Sanitizer
from pagt.verifier.parser.base import SanitizerReport
from pagt.verifier.parser.address import AddressSanitizerReport
from pagt.verifier.parser.kerneladdress import KernelAddressSanitizerReport
from pagt.verifier.parser.jazzer import JazzerReport


def get_sanitizer_parser(sanitizer: Sanitizer) -> "SanitizerReport":
    if sanitizer == Sanitizer.AddressSanitizer:
        return AddressSanitizerReport
    elif sanitizer == Sanitizer.KernelAddressSanitizer:
        return KernelAddressSanitizerReport
    elif sanitizer == Sanitizer.JazzerSanitizer:
        return JazzerReport
    else:
        raise ValueError(f"Unknown sanitizer: {sanitizer}")
