"""Exercise the installed month bridge, including a fresh-process read after each choice."""

import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

runtime = Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0, str(runtime / "lib"))
from openpyxl import Workbook


def invoke(work, action, text="", files=()):
    request = {
        "period": "2026-10",
        "text": text,
        "uploads": [{"name": f.name, "path": str(f)} for f in files],
    }
    result = subprocess.run(
        [sys.executable, "-B",
         str(runtime / "native/month.py"), str(work), "2026-10", action],
        input=json.dumps(request), encoding="utf-8", capture_output=True, timeout=80,
        env={**os.environ, "PSI_RUNTIME": str(runtime), "PYTHONUTF8": "1"},
    )
    if result.returncode:
        raise RuntimeError(result.stdout or result.stderr)
    return json.loads(result.stdout)


with TemporaryDirectory(prefix="molly-conflicts-") as folder:
    root = Path(folder).resolve()
    files = []
    for amount in (501, 502):
        f = root / f"模拟营收{amount}.xlsx"
        book = Workbook()
        book.active.append(["日期", "营业收入"])
        book.active.append([date(2026, 10, 1), amount])
        book.active.append(["合计", amount])
        book.save(f)
        files.append(f)
    for choice, expected in [("采用新版", "502"), ("保留原版", "501")]:
        work = root / expected
        work.mkdir()
        first = invoke(work, "check_month", files=files[:1])
        assert first["部分核算"]["已核实营收"] == "501"
        conflict = invoke(work, "check_month", files=files[1:])
        assert "revenues" in conflict["待核对"]
        result = invoke(work, "draft_month", f"2026-10 {choice} 营收表")
        replay = invoke(work, "check_month")
        for receipt in (result, replay):
            assert not receipt.get("待核对"), receipt
            assert receipt["部分核算"]["已核实营收"] == expected, receipt
        assert not list(work.glob("*定稿*"))
        print("PASS", choice, expected, "persisted")
