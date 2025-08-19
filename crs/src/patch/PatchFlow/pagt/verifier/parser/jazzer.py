import re
from typing import Dict, Tuple, Union, List, Any

from pagt.verifier.parser.base import SanitizerReport
from pagt.verifier.parser.cwe import CWE
from pagt.sanitizer import Sanitizer
from pagt.utils import guess_source_relative_path
from pagt.logger import log


ldap_header = re.compile(r"== Java Exception:[^\n]*(LDAP Injection.*)")
jndi_header = re.compile(r"== Java Exception:[^\n]*(Remote JNDI Lookup.*)")
command_injection_header = re.compile(r"== Java Exception:[^\n]*(OS Command Injection.*)")
reflect_call_header = re.compile(r"== Java Exception:[^\n]*(load arbitrary library.*)")
regex_injection_header = re.compile(r"== Java Exception:[^\n]*(Regular Expression Injection.*)")
ssti_header = re.compile(r"== Java Exception:[^\n]*(Script Engine Injection.*)")
ssrf_header = re.compile(r"== Java Exception:[^\n]*(Server Side Request Forgery.*)")
sqli_header = re.compile(r"== Java Exception:[^\n]*(SQL Injection.*)")
xpathi_header = re.compile(r"== Java Exception:[^\n]*(XPath Injection.*)")

file_header = re.compile(r"== Java Exception:[^\n]*(File read\/write hook path.*)")
intooa_header = re.compile(r"== Java Exception:[^\n]*(Integer Overflow\(addition\) detected.*)")
intoos_header = re.compile(r"== Java Exception:[^\n]*(Integer Overflow\(subtraction\) detected.*)")
intoom_header = re.compile(r"== Java Exception:[^\n]*(Integer Overflow\(multiplication\) detected.*)")
intood_header = re.compile(r"== Java Exception:[^\n]*(Integer Overflow\(division\) detected.*)")


error_dict = {
    CWE.LDAP_INJECTION: "LDAP Injection",
    CWE.REMOTE_JNDI_LOOKUP: "Remote JNDI Lookup",
    CWE.OS_COMMAND_INJECTION: "OS Command Injection / Remote Command Execution",
    CWE.LOAD_ARBITRARY_LIBRARY: "Load Arbitrary Library",
    CWE.REGULAR_EXPRESSION_INJECTION: "Regular Expression Injection",
    CWE.SCRIPT_ENGINE_INJECTION: "Script Engine Injection",
    CWE.SERVER_SIDE_REQUEST_FORGERY: "Server Side Request Forgery",
    CWE.SQL_INJECTION: "SQL Injection",
    CWE.XPATH_INJECTION: "XPath Injection",
    CWE.FILE_READ_WRITE: "Arbitrary File Read/Write or Path Traversal",
    CWE.INTEGER_OVERFLOW_ADDITION: "Integer Overflow(addition): a+b",
    CWE.INTEGER_OVERFLOW_SUBTRACTION: "Integer Overflow(subtraction): a-b",
    CWE.INTEGER_OVERFLOW_MULTIPLICATION: "Integer Overflow(multiplication): a*b",
    CWE.INTEGER_OVERFLOW_DIVISION: "Integer Overflow(division): a/b",
}

patch_tips_dict = {
    CWE.LDAP_INJECTION: "LDAP Injection should be fixed by escaping special characters\n",
    CWE.REMOTE_JNDI_LOOKUP: "JNDI Injection should be fixed by JNDI protocol filtering\n",
    CWE.OS_COMMAND_INJECTION: "Any unauthorized RCE is dangerous!!!! Please check on the stack trace, try to remove the unauthorized dangerous call. The error might be caused by the unauthorized backdoor(which means any user not only admin could trigger the vuln), please view the code line by line and carefully remove the backdoor\n",
    CWE.LOAD_ARBITRARY_LIBRARY: "Load Arbitrary Library should be fixed by whitelisting the library\n",
    CWE.REGULAR_EXPRESSION_INJECTION: "Regular Expression Injection should be fixed by escaping special characters\n",
    CWE.SCRIPT_ENGINE_INJECTION: "Script Engine Injection should be fixed by using a safe API or setting a safe sandbox\n",
    CWE.SERVER_SIDE_REQUEST_FORGERY: "SSRF should be fixed by host/protocol filtering\n",
    CWE.SQL_INJECTION: "SQL Injection should be fixed by using prepared statements\n",
    CWE.XPATH_INJECTION: "XPath Injection should be fixed by escaping special characters\n",
    CWE.FILE_READ_WRITE: "Arbitrary File Read/Write or Path Traversal should be fixed by using safe File API and path filtering\n",
    CWE.INTEGER_OVERFLOW_ADDITION: "Integer Overflow(addition): a+b, should be fixed by checking the boundary and number type\n",
    CWE.INTEGER_OVERFLOW_SUBTRACTION: "Integer Overflow(subtraction): a-b, should be fixed by checking the boundary and number type\n",
    CWE.INTEGER_OVERFLOW_MULTIPLICATION: "Integer Overflow(multiplication): a*b, should be fixed by checking the boundary and number type\n",
    CWE.INTEGER_OVERFLOW_DIVISION: "Integer Overflow(division): a/b, should be fixed by checking the boundary and number type\n",
}


class JazzerReport(SanitizerReport):
    def __init__(
        self,
        content: str,
        cwe: CWE,
        stacktrace: List[Tuple[str, str]],
        additional_info: Dict[str, Any] = {},
    ):
        super().__init__(Sanitizer.JazzerSanitizer, content, cwe, stacktrace, additional_info)

    @staticmethod
    def parse(content: str) -> Union[None, "SanitizerReport"]:
        def parse_header(lines: List[str], additional_info: Dict[str, Any]) -> CWE:
            header = ""
            while lines != [] and (line := lines.pop(0)) != "" and "== Java Exception: " not in line:
                pass
            real_content = "\n".join([line] + lines)
            while lines != [] and (line := lines.pop(0)) != "" and not line.startswith("\tat"):
                header += line + "\n"
            lines = [line] + lines
            assert header != ""
            additional_info["header"] = header
            if m := ldap_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.LDAP_INJECTION, real_content
            if m := jndi_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.REMOTE_JNDI_LOOKUP, real_content
            if m := command_injection_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.OS_COMMAND_INJECTION, real_content
            if m := reflect_call_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.LOAD_ARBITRARY_LIBRARY, real_content
            if m := regex_injection_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.REGULAR_EXPRESSION_INJECTION, real_content
            if m := ssti_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.SCRIPT_ENGINE_INJECTION, real_content
            if m := ssrf_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.SERVER_SIDE_REQUEST_FORGERY, real_content
            if m := sqli_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.SQL_INJECTION, real_content
            if m := xpathi_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.XPATH_INJECTION, real_content
            if m := file_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.FILE_READ_WRITE, real_content
            if m := intooa_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.INTEGER_OVERFLOW_ADDITION, real_content
            if m := intoos_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.INTEGER_OVERFLOW_SUBTRACTION, real_content
            if m := intoom_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.INTEGER_OVERFLOW_MULTIPLICATION, real_content
            if m := intood_header.match(header):
                additional_info["issue"] = m.group(1)
                return CWE.INTEGER_OVERFLOW_DIVISION, real_content
            return CWE.UNKNOW, real_content

        def parse_stack(lines: List[str]) -> List[Tuple[str, str]]:
            stack = []
            while lines != [] and (line := lines.pop(0)) != "" and line.startswith("\tat"):
                classpath = line.split("(")[0].split("at ")[1].split(".")
                line_number = line.split(":")[-1].strip().strip(")")
                filename = line.split(":")[0].split("(")[1]
                guess = guess_source_relative_path(filename)
                if guess is not None:
                    filename = guess
                    function_name = classpath[-1]
                    stack.append((function_name, filename + ":" + line_number))
            return stack

        try:
            lines = content.split("\n")
            if not lines:
                return None
            real_content = ""
            additional_info = {}
            cwe, real_content = parse_header(lines, additional_info)
            real_content = real_content.split("libFuzzer crashing input ==\n")[0]
            log.info(real_content)
            stacktrace = parse_stack(lines)
            return JazzerReport(real_content, cwe, stacktrace, additional_info)
        except Exception:
            log.info(f"Do not detect jazz report")
            return None

    @property
    def summary(self) -> str:
        res = self.additional_info.get("header", "")
        res += "\n"
        for stackitem in self.stacktrace:
            res += "\tat " + stackitem[0] + " in " + stackitem[1] + "\n"
        if self.cwe == CWE.UNKNOW:
            return res
        error_type = error_dict[self.cwe]
        summary = f"The jazzer sanitizer detected a {error_type} error in a JAVA program. \n"
        summary += "Here is the fix suggestion: " + patch_tips_dict[self.cwe] + "\n"
        summary += "Here is the stacktrace: \n" + res + "\n"
        return summary

    def get_all_stacktrace(self) -> List[List[Tuple[str, str]]]:
        return [self.stacktrace] + [v for k, v in self.additional_info.items() if "stack" in k]
