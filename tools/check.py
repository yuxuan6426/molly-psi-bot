"""Verify the local runtime, run generated cases without a model or a store account."""
from pathlib import Path
import hashlib, json, os, subprocess, sys
root = Path(__file__).resolve().parents[1]
runtime = root / "runtime"
manifest = runtime / "config/asc-suites-manifest.json"
if not __debug__:
    raise SystemExit("Run without -O so the checks are active")
for name, sha in json.loads(manifest.read_text("utf-8"))["files"].items():
    if hashlib.sha256((runtime / name).read_bytes()).hexdigest() != sha:
        raise SystemExit(f"Unexpected source change: {name}. Review the edit before updating the manifest.")
def run(*args):
    subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=root,
                   check=True, env={**os.environ, "PYTHONUTF8": "1", "PYTHONOPTIMIZE": ""})
run(runtime / "suite/molly_engine.py", "test")
if os.name == "nt":
    run(root / "tests/conflicts.py", runtime)
else:
    print("Windows-only ledger checks skipped")
print("OK · synthetic data only")
