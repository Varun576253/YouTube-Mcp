"""Enforce the SRS line and critical-module branch thresholds."""

import json
import sys
from pathlib import Path

data = json.loads(Path(sys.argv[1]).read_text())
total = data["totals"]
line = total["covered_lines"] / total["num_statements"] * 100
assert line >= 80, f"Overall line coverage {line:.2f}% < 80%"
for name in ["models.py", "service.py", "store.py", "cli.py"]:
    stats = next(v["summary"] for p, v in data["files"].items() if p.replace("\\", "/").endswith("/" + name))
    branch = stats["covered_branches"] / stats["num_branches"] * 100
    assert branch >= 90, f"{name} branch coverage {branch:.2f}% < 90%"
    print(f"{name}: {branch:.2f}% branch coverage")
print(f"Overall: {line:.2f}% line coverage; thresholds passed")
