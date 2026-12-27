"""Fail if any download listed in docs/app.js (the DL array) is not tracked by git."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

source = (ROOT / "docs" / "app.js").read_text(encoding="utf-8")
block = re.search(r"const DL = \[(.*?)\n\s*\];", source, re.S)
paths = re.findall(r"\[\s*'[^']*',\s*'([^']+)'\s*\]", block.group(1)) if block else []
if not paths:
    sys.exit("FAIL: no download paths found in docs/app.js")

tracked = set(subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
              .stdout.decode("utf-8").split("\0"))
missing = [p for p in paths if p not in tracked]
for p in paths:
    print("MISSING" if p in missing else "ok     ", p)
if missing:
    sys.exit(f"FAIL: {len(missing)} of {len(paths)} download paths are not in git ls-files")
print(f"All {len(paths)} download paths are tracked by git.")
