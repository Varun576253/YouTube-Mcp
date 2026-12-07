# Stage 3 testing report

Project 1 · Mega Knight YouTube Video Intelligence MCP · 7 December 2026

## Plan and environment

The test suite covers domain logic, official API integration, the MCP system boundary, and regression and security cases. Unit tests use the fixture provider and an in-memory or temporary SQLite ledger. Integration tests use HTTP mocks, isolated stores, and test doubles for OAuth and terminal consent. System tests launch the actual MCP server over stdio through the official Python SDK. The automated suite runs without a Google account or live YouTube writes.

Reproduce from the repository root with Python 3.12 and the pinned dependency environment. Use a new output filename when rerunning full validation.

```powershell
.\.venv\Scripts\python.exe scripts/run_validation.py --output tmp/submission-validation.json
.\.venv\Scripts\python.exe scripts/evaluate_skills.py --include-local-check --output tmp/submission-skills.json
```

The [development plan](full_development_plan.md#7-test-and-acceptance-plan) describes the test layers and acceptance scenarios. The [traceability matrix](traceability.md) links requirements to implementation, regression tests, skills, and design notes.

## Test cases and outcomes

| Scope | Case and expected result | Test evidence |
| --- | --- | --- |
| FR-1 video similarity | Retrieve seed metadata, exclude the seed from similar results, preserve ranking evidence, and reject unsupported references. | [Core tests](../tests/test_core.py), [SDK stdio system test](../tests/test_mcp.py) |
| FR-2 channel similarity | Sample source uploads, enforce result bounds, and return stable channel IDs across ties. | [Regression tests](../tests/test_regressions.py), [SDK stdio system test](../tests/test_mcp.py) |
| FR-3 recommendations | Combine supported library sources, deduplicate candidates, and exclude already known videos unless requested. | [Core tests](../tests/test_core.py), [Regression tests](../tests/test_regressions.py), [SDK stdio system test](../tests/test_mcp.py) |
| FR-4 bounded library analysis | Report duration and date coverage, use explicit period boundaries, and handle missing history and same-name channels. | [Review regressions](../tests/test_review_fixes.py), [SDK stdio system test](../tests/test_mcp.py) |
| FR-5 constrained playlist | Enforce duration and language bounds. Freeze the preview, require exact approval, and report the URL or reconciliation status. Mocked live HTTP verifies search order, clickable links, channel binding, private visibility, and saved item order. | [Core tests](../tests/test_core.py), [Mocked YouTube integration](../tests/test_provider.py), [SDK stdio system test](../tests/test_mcp.py) |
| Negative and recovery cases | Reject invalid references, infeasible constraints, expired previews and exhausted quota. Record partial or ambiguous writes and avoid duplicate creation. | [Regression tests](../tests/test_regressions.py), [Defect log](defects.md) |
| Security and authorization | Treat metadata as untrusted, reject missing or cross-account consent and redirected approvals, isolate profiles, and redact provider errors. | [CLI and response tests](../tests/test_cli_responses.py), [Review regressions](../tests/test_review_fixes.py), [SDK stdio system test](../tests/test_mcp.py) |

The [execution record](evidence/submission_verification_20261207.json) contains the test count, coverage gates, engineering checks, and skill scenarios. The live read-only MCP check retrieved three real watch URLs. Live playlist creation and reconciliation were exercised with mocked YouTube HTTP responses. The automated report makes no real-account write claim.

## Skill evaluation

| Skill | Executed scenarios |
| --- | --- |
| [video-to-playlist](../skills/video-to-playlist/SKILL.md) | Success, rejection, unavailable seed, infeasible constraints, and partial write. |
| [local-check](../skills/local-check/SKILL.md) | A healthy fixture checkout and an intentionally broken setup, with the expected pass and fail reports. |
| [brain-ingest](../skills/brain-ingest/SKILL.md) | Preserve source and provenance while treating untrusted content as data. |
| [brain-refine](../skills/brain/brain-refine/SKILL.md) | Merge duplicates without losing text and repair stale vault links. |
| [brain-query](../skills/brain/brain-query/SKILL.md) | Cite supporting notes and identify questions with insufficient evidence. |

See the [Stage 3 review note](../brain/projects/youtube-mcp/stage-3-testing-review.md) for evidence boundaries and pending human review.
