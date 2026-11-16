#!/usr/bin/env bash
# Validate an isolated copy; do not reuse the Windows virtual environment.
set -euo pipefail
source_root="$(pwd)"
validation_dir="$(mktemp -d /tmp/youtube-mcp-validation.XXXXXX)"
tar --exclude='./.venv' --exclude='./.git' --exclude='./tmp' --exclude='./dist' \
    --exclude='./output' --exclude='./.codex' --exclude='*/__pycache__' \
    --exclude='./.coverage*' -cf - . | tar -xf - -C "$validation_dir"
cd "$validation_dir"
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock > install.log 2>&1
.venv/bin/python -m pip install --no-deps -e . >> install.log 2>&1
set +e
.venv/bin/python scripts/run_validation.py > validation.log 2>&1
validation_exit=$?
set -e
cp docs/evidence/validation.json "$source_root/docs/evidence/linux_validation.json"
cp tmp/coverage.json "$source_root/docs/evidence/linux_coverage.json"
cp validation.log "$source_root/tmp/linux-validation.log"
cp install.log "$source_root/tmp/linux-install.log"
printf 'Linux validation copy: %s\nValidation exit: %s\n' "$validation_dir" "$validation_exit"
exit "$validation_exit"
