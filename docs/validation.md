# Validation record - 2026-11-09

## Current verification on 21 November 2026

The main revision `20bafcbec52822ae807c7a609c4338646eff2e72` is merged. [Hosted run 44899467257](https://github.com/Varun576253/youtube-video-intelligence-mcp/actions/runs/44899467257) passed all required steps with 139 tests, 97.39% line coverage and eight skill scenarios. [Current laptop verification](local_verification_20261121.md) records 155 passing tests, 97.29% line coverage, all nine engineering checks, a passing scripted MCP demo and ten passing skill scenarios in ordinary PowerShell. These follow-up changes are published in [PR #24](https://github.com/Varun576253/youtube-video-intelligence-mcp/pull/24); the baseline hosted run covers the earlier main revision. Current follow-up CI is shown on the PR. The [supplied team roster](team.md) and [final SRS alignment](srs_alignment.md) now apply. All human stage decisions and live gates remain pending. Earlier entries below are historical and do not describe the current merge or CI status.

## Historical records and detailed evidence

Resumed session on 21 November: the independently runnable tooling subset now passes **12 tests**, including DEF-21's emoji-path regression. [Fresh run evidence](evidence/resumption_20261121.json) and [JUnit](evidence/resumed_tooling_fixed_20261121.xml) record the current environment and limits. Full local validation still needs the locked dependencies; this subset does not replace the historical full-suite evidence below.

Executed locally by Codex (AI) on Windows 11, Python 3.12.14, official mcp 2.3.0 SDK Client/Server. No live YouTube calls, account mutations, real human approvals or remote publication occurred. Full captured command arrays, stdout, stderr and exit codes are in [validation JSON](evidence/validation.json).

All commands below ran from the repository root. `PY` means the exact executable `C:/Users/varun/OneDrive/Documents/ChatGPT/SE_Lab/.venv/Scripts/python.exe` (not a different system Python). Bare `python` was unavailable in this PowerShell PATH; subsequent commands used this interpreter.

| Exact command (PY as defined above) | Result |
|---|---|
| `PY -m build` | Exit 0 |
| `PY -m ruff check src tests scripts` | Exit 0 |
| `PY -m ruff format --check src tests scripts` | Exit 0 |
| `PY -m pytest -q --cov=youtube_mcp --cov-branch --cov-report=term-missing --cov-report=json:tmp/coverage.json` | Exit 0 |
| `PY scripts/check_coverage.py tmp/coverage.json` | Exit 0 |
| `PY scripts/validate_repository.py` | Exit 0 |
| `PY scripts/scan_secrets.py` | Exit 0 |
| `PY scripts/benchmark.py` | Exit 0 |
| `PY scripts/export_contract.py` | Exit 0 |
| `PY -m pip check` | Exit 0 |

Earlier automated result before DEF-14: **112 passed**, including actual MCP stdio FR1..5 and fault/security cases. Overall line coverage **96.97%**; critical branch coverage: models 90.91%, service 97.50%, store 90.91%, CLI 95.83%. All enforced thresholds passed. Child stdio processes are asserted separately; direct server tests measure adapter code coverage.

| Additional exact command | Observed result |
|---|---|
| `PY scripts/evaluate_skills.py --include-local-check` | Ten executed workflow scenarios passed; healthy local-check passed all steps; deliberately broken setup was correctly reported failed |
| `PY scripts/knowledge.py ingest --id 13-policy-recheck --title "Policy recheck and release boundary" --source https://developers.google.com/youtube/terms/developer-policies --summary "Rechecked 2026-11-09: III.E.4.h still restricts derived API data. Section III.L describes additional allowances for audited developers who explicitly applied for permission. This project has no such evidence. Keep every live derived workflow and live account commit gated. Synthetic fixtures permit algorithm verification without representing provider clearance." --requirements FR-1 FR-2 FR-3 FR-4 FR-5 BR-06` | Source-backed inbox note created |
| `PY scripts/knowledge.py refine` | Note 13 distilled, index/log updated |
| `PY scripts/knowledge.py query --question "derived policy permission"` | Retrieved cited notes 13/04 and disclosed evidence limitation |
| `PY scripts/update_matrix.py` | 79 requirement rows generated; issue/PR placeholders explicitly planned |
| `PY -m pip install -r requirements.lock` | Installed/verified pinned dependencies |
| `PY -m pip install --no-deps -e .` | Installed local package 0.2.0 |
| `PY -m ruff check src tests scripts --fix` and `PY -m ruff format src tests scripts` | Formatting/lint fixes applied; final check commands above passed |
| `PY C:/Users/varun/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/SKILL-NAME` (each of five skill folders) | All five structurally valid; separate from behavioral evaluation |
| `./tmp/gitleaks/gitleaks.exe dir . --redact --no-banner --config .gitleaks.toml --report-format json --report-path docs/evidence/gitleaks.json` | Exit 0, no leaks; [redacted report](evidence/gitleaks.json) is empty |

The first gitleaks run without the generated-directory exclusions returned exit 1: forty findings in installed third-party .venv code and one in the downloaded scanner README under tmp. File/rule locations were inspected without exposing values. The checked-in config excludes those generated directories, never src/tests/docs/brain/skills. The scoped rerun passed. Earlier stdio validation failures (error prefix and absent structured content) were corrected and covered by DEF-11; the initial checklist write did not persist and was reconstructed transparently. These failures are not presented as successful runs.

Performance: thirty runs each, local SQLite-memory fixture profile. Ranking 100 candidates p95=0.002923s; cached metadata read p95=0.000069s. Both thresholds passed. Environment and raw summary: [performance](evidence/performance.json).

Executed skill evidence: [scenario transcript](evidence/skill_evaluations.json), [healthy local-check](evidence/local_check.json). The ten scenarios are five product paths (success/rejection/missing seed/infeasible/partial), ingest of hostile text as data, duplicate/link refinement, supported/unsupported query, healthy setup and broken setup. Consent in harness/tests is a synthetic test double, not human approval. The current set is one dated local execution, not four historical stage submissions or an independent human skills assessment.

External validation remains pending: hosted Linux CI and branch protection; actual browser OAuth/OS-vault integration; authorized basic live read; chosen conversational desktop-host demo; provider-policy permission for derived features; isolated trusted approval deployment; real contributor history/issues/PRs; human reviews at Requirements, Design, TestingCI, Review; release tag. See [completion matrix](completion_matrix.md), [deviations](deviations.md), and [stage reviews](stage_reviews.md).


## Linux validation follow-up

Executed `wsl -d Ubuntu -- bash scripts/validate_linux.sh` in an isolated Linux copy with Python 3.12.15. Build, lint/format, all 112 tests, coverage thresholds, knowledge links, secret-pattern scan, benchmark, schema export and pip dependency checks passed. [Linux command evidence](evidence/linux_validation.json) and [Linux coverage](evidence/linux_coverage.json) preserve exact results. This closes local Linux validation; GitHub-hosted CI still requires a remote repository. Docker Desktop was installed but its daemon was not running; Ubuntu WSL was used instead.


## Hosted CI follow-up

[GitHub Actions run](https://github.com/Varun576253/youtube-video-intelligence-mcp/actions/runs/42517272930) passed for implementation commit `8cb6433f0bf5d388e8946de94b15ae3039018604`. Actual hosted result: 112 tests passed in 4.65s, 97.19% overall line coverage, critical branch thresholds passed, eight automated product/knowledge skill scenarios ran, and gitleaks reported no leaks. Local healthy/broken local-check skill scenarios are separately recorded in the ten-case local report. [Job/step evidence](evidence/github_ci.json) preserves the verified result. This closes hosted offline CI execution, not live verification or human review.


## Follow-up engineering review and demonstration

After the storage permission correction (DEF-14/#23), `python scripts/run_validation.py` passed all required commands with **114 tests** on Windows; `wsl -d Ubuntu -- bash scripts/validate_linux.sh` also passed with **114 tests** on Linux. The latest JSON records contain exact commands/metrics. `python scripts/demonstrate_mcp.py` executed a full actual-stdio demonstration through all discovery/analysis/preview stages and refusal of unapproved creation, with no approval records or writes. See [transcript](evidence/mcp_demonstration.json), [human review handoff](review_handoff.md) and [live release packet](live_release_handoff.md). This is AI engineering evidence; it does not satisfy human stage acceptance or live provider verification.

## Local review follow-up â€” 2026-11-09

Codex (AI), Windows workspace, uncommitted review changes: `python -m build` passed; `ruff check src tests scripts` passed; `ruff format --check src tests scripts` passed (27 files); `pytest -q` passed (115 tests). The new two-connection quota regression failed before the fix. Built source archive inspected: PROJECT_STATUS.md present. This is local evidence, not hosted CI or human sign-off. See [review](local_review.md).

## Local implementation verification - 9 November 2026

All six requested commands passed against the uncommitted local fixes. The exact executables, captured output and exit codes are in [local validation JSON](evidence/local_review_validation.json). Use the existing `.venv`; bare system Python was not substituted.

| Command | Result |
|---|---|
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\python.exe -m build` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\ruff.exe check src tests scripts` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\ruff.exe format --check src tests scripts` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\pytest.exe -q` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\python.exe scripts/validate_repository.py` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\python.exe scripts/scan_secrets.py` | Exit 0 |

**Full test suite: 139 passed.** A supplementary branch-coverage run also passed all 139 tests: overall line coverage 97.29%; models 90.91%, service 97.54%, store 94.00%, CLI 95.83% branch coverage. Eight affected product/knowledge workflow scenarios executed successfully; see [local skill record](evidence/local_review_skills.json). Existing ten-case reports are historical and are not presented as fresh runs of every skill.

Test-first proof: the initial 15 new review cases produced **10 failed, 5 passed** before implementation fixes, then all 15 passed after the initial correction. [Original failing output](evidence/local_review_red.txt) is preserved; later expanded cases bring the review regression module to 23 cases, plus one actual stdio client scenario. The final suite also retains the pre-existing quota-stop regression and all expiry, ownership, replay and policy-gate tests.

Packaging review: the pre-existing PROJECT_STATUS.md sdist addition remains in pyproject.toml. Source archive inspection confirmed that entry point and both new modules (contracts.py/errors.py); wheel inspection confirmed both new modules. The quota stop is checked in both reserve and transactional charge, including an existing cross-connection reservation. A new zero-dispatch/day-reset case verifies no attempted request is charged after the stop and that a fresh workflow can resume on the next configured day.

This verification is Windows/Python 3.12.14 local evidence for an uncommitted revision. Earlier Linux/hosted CI results remain tied to their earlier snapshots; no new remote result or human acceptance is claimed. Live derived features and account commits remain policy-gated. No credential access, real human approval, live mutation, review submission, merge, commit, push or release was performed.

Human decisions still needed: review/accept the API 1.1 client migration and correctness changes; genuinely perform Requirements, Design, TestingCI and Review acceptance; resolve existing deployment/provider/live-verification blockers. See [local review](local_review.md) and [project status](../PROJECT_STATUS.md).

## Local implementation verification - 9 November 2026

All six requested commands passed against the uncommitted local fixes. The exact executables, captured output and exit codes are in [local validation JSON](evidence/local_review_validation.json). Use the existing `.venv`; bare system Python was not substituted.

| Command | Result |
|---|---|
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\python.exe -m build` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\ruff.exe check src tests scripts` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\ruff.exe format --check src tests scripts` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\pytest.exe -q` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\python.exe scripts/validate_repository.py` | Exit 0 |
| `C:\Users\varun\OneDrive\Documents\ChatGPT\SE_Lab\.venv\Scripts\python.exe scripts/scan_secrets.py` | Exit 0 |

**Full test suite: 139 passed.** A supplementary branch-coverage run also passed all 139 tests: overall line coverage 97.29%; models 90.91%, service 97.54%, store 94.00%, CLI 95.83% branch coverage. Eight affected product/knowledge workflow scenarios executed successfully; see [local skill record](evidence/local_review_skills.json). Existing ten-case reports are historical and are not presented as fresh runs of every skill.

Test-first proof: the initial 15 new review cases produced **10 failed, 5 passed** before implementation fixes, then all 15 passed after the initial correction. [Original failing output](evidence/local_review_red.txt) is preserved; later expanded cases bring the review regression module to 23 cases, plus one actual stdio client scenario. The final suite also retains the pre-existing quota-stop regression and all expiry, ownership, replay and policy-gate tests.

Packaging review: the pre-existing PROJECT_STATUS.md sdist addition remains in pyproject.toml. Source archive inspection confirmed that entry point and both new modules (contracts.py/errors.py); wheel inspection confirmed both new modules. The quota stop is checked in both reserve and transactional charge, including an existing cross-connection reservation. A new zero-dispatch/day-reset case verifies no attempted request is charged after the stop and that a fresh workflow can resume on the next configured day.

This verification is Windows/Python 3.12.14 local evidence for an uncommitted revision. Earlier Linux/hosted CI results remain tied to their earlier snapshots; no new remote result or human acceptance is claimed. Live derived features and account commits remain policy-gated. No credential access, real human approval, live mutation, review submission, merge, commit, push or release was performed.

Human decisions still needed: review/accept the API 1.1 client migration and correctness changes; genuinely perform Requirements, Design, TestingCI and Review acceptance; resolve existing deployment/provider/live-verification blockers. See [local review](local_review.md) and [project status](../PROJECT_STATUS.md).


## Publication verification — 21 November 2026

Owner-authorized publication of the local review fixes to the existing branch/PR; no merge or human acceptance. Fresh Windows/Python 3.12.14 commands from repository root (using `.venv/Scripts` executables):

| Command | Actual result |
|---|---|
| `.venv/Scripts/python.exe -m build` | Exit 0; sdist and wheel built |
| `.venv/Scripts/ruff.exe check src tests scripts` | Exit 0; all checks passed |
| `.venv/Scripts/ruff.exe format --check src tests scripts` | Exit 0; 31 files already formatted |
| `.venv/Scripts/pytest.exe -q` | Exit 0; 139 passed in 10.83s |
| `.venv/Scripts/python.exe scripts/validate_repository.py` | Exit 0; 13 notes and links validated |
| `.venv/Scripts/python.exe scripts/scan_secrets.py` | Exit 0; 105 text files scanned |
| `.venv/Scripts/pytest.exe -q --cov=youtube_mcp --cov-branch --cov-report=json:tmp/push-coverage.json --cov-report=term` | Exit 0; 139 passed in 12.22s |
| `.venv/Scripts/python.exe scripts/check_coverage.py tmp/push-coverage.json` | Exit 0; 97.29% line coverage, branch thresholds passed |
| `.venv/Scripts/python.exe scripts/evaluate_skills.py` | Exit 0; 8 executed scenarios; output preserved separately as [publication skill evidence](evidence/push_skill_evaluations.json) |

The original ten-scenario skill evidence is preserved. Local secret scanning is pattern-based; hosted CI additionally runs gitleaks. These results do not establish live compliance or human acceptance. Hosted CI for the publication commit requires its own result; older hosted runs remain historical.


## Current local evidence

[Tooling JUnit record](evidence/tooling_tests_20261121.xml): 11 passed. [Knowledge workflows](evidence/knowledge_workflows_20261121.json): three passed, plus cited retrieval from the actual vault. [Current full validation attempt](evidence/validation_20261121_yashwanth.json): failed/incomplete dependency setup; coverage correctly skipped after failed tests. [Initial local-check attempt](evidence/local_check_20261121_yashwanth.json) records missing modules and the initially unavailable diagram duplicates; those diagram links are now consolidated onto the maintained Mermaid design. These failures are retained as historical observations, not overwritten. [Input document hashes and SRS identifiers](evidence/input_documents_20261121.json) identify the supplied documents.
