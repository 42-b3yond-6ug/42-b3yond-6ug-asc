import os
import subprocess
import tempfile
from pagt.utils import get_crs_scratch_space


def symbolize_kasan_report(report: bytes, test_path: str) -> str:
    with tempfile.NamedTemporaryFile(mode="wb", delete=False) as tmpf:
        tmpf.write(report)

    vmlinux_path = os.path.dirname(subprocess.getoutput(f"find {test_path}/src -maxdepth 2 -name vmlinux").strip())
    SYZ_SYMBOLIZER = os.path.join(get_crs_scratch_space(), "patch/syzkaller/bin/syz-symbolize")
    proc = subprocess.Popen(
        [SYZ_SYMBOLIZER, tmpf.name],
        cwd=vmlinux_path,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    rep, _ = proc.communicate()
    rep = rep.replace(b"\r\r", b"").decode("utf-8", errors="ignore")

    return rep
