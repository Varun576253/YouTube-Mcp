"""Offline working-tree secret pattern scan. Complements gitleaks in CI."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
patterns = [
    re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"ya29\.[0-9A-Za-z_-]{20,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r'"refresh_token"\s*:\s*"(?!synthetic)[^"]{15,}"'),
]
excluded = {".git", ".venv", ".pytest_cache", ".ruff_cache", "__pycache__", "tmp", "dist", "output"}
checked = 0
for path in ROOT.rglob("*"):
    if not path.is_file() or any(part in excluded for part in path.relative_to(ROOT).parts):
        continue
    if path.suffix not in {".py", ".md", ".json", ".toml", ".yml", ".yaml", ".lock", ".txt"}:
        continue
    text = path.read_text(encoding="utf-8-sig")
    checked += 1
    if any(pattern.search(text) for pattern in patterns):
        raise SystemExit(f"Secret pattern found in {path.relative_to(ROOT)} (value withheld)")
print(
    f"Secret pattern scan passed: {checked} text files. This is not a full entropy/history scan; CI also uses gitleaks."
)
