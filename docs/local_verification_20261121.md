# Laptop verification on 21 November 2026

The installed project passes all automated engineering checks and the scripted fixture demonstration on Yashwanth's laptop. Yashwanth ran the final commands in ordinary PowerShell; Codex inspected their saved reports. This records engineering execution, not a human review or live YouTube approval. The owner subsequently authorized publication in [draft PR #24](https://github.com/Varun576253/youtube-video-intelligence-mcp/pull/24) on `codex/megaknight-local-verification`. The execution records below describe the verified prepublication working tree.

## Verified result

| Check | Observed result |
|---|---|
| Environment | Windows 11 build 26300, Python 3.12.6, locked dependencies, editable project 0.2.0 |
| Build | Wheel and source distribution passed |
| Lint and format | Passed; 37 Python files formatted |
| Complete automated suite | 155 passed in 15.68 seconds, including four actual MCP stdio tests |
| Coverage | 97.29% lines; all configured branch thresholds passed |
| Knowledge | 13 distilled notes; skill, ADR and local links passed |
| Secret-pattern scan | Passed; complements the baseline hosted gitleaks result |
| Performance | Both 30-run ranking/cache targets passed |
| Dependency consistency | pip check passed |
| Scripted MCP demonstration | Eight tools discovered; discovery, recommendations, analysis, preview and unapproved-write refusal passed |
| Skill evaluations | All ten scenarios passed; healthy local-check passed, deliberately broken setup correctly reported failure |

Evidence: [complete validation](evidence/validation_20261121_160938_600973.json), [MCP transcript](evidence/mcp_demo_20261121_final.json), [ten skill scenarios](evidence/skills_20261121_final.json). Validation was recorded at 21:40 IST on 21 November. The [performance report](evidence/performance_20261121_161000_107459.json) records approximately 1.27 ms p95 for ranking 100 candidates and 0.073 ms p95 for cached reads. These are fixture measurements excluding AI-client and network latency.

The demo found five similar videos, two similar channels and four recommendations. Its strict English Python proposal contains three videos totalling 1,140 seconds, with each at most 1,200 seconds. It reports 6,060 unused seconds against the 7,200-second upper bound. Creation without approval was refused, with no approval or operation record created. Positive creation scenarios in tests use explicitly labelled synthetic consent doubles.

The older hosted result covers main revision `20bafcbec52822ae807c7a609c4338646eff2e72`: 139 tests and 97.39% line coverage. It remains separate from this larger working tree. Hosted CI for the authorized follow-up and human acceptance are pending.

## Fixes made during setup

- DEF-21: retain UTF-8 in generated Codex TOML so emoji checkout and state paths remain valid.
- DEF-22: explicitly expose `src` for editable builds, avoiding an unlisted build helper. Installation succeeds with the existing lockfile and no new dependency.
- DEF-23: benchmark runs save fresh reports and refuse to overwrite an existing destination. The original performance record remains unchanged.
- DEF-24: run the MCP smoke check in a subprocess with a 45-second timeout, so event-loop startup cannot hang local-check indefinitely.

All fixes have regressions. Three saved tooling files were also formatted. Application runtime files under `src/youtube_mcp` were preserved.

## Restricted session diagnosis

Inside the coding session, even `asyncio.run(asyncio.sleep(0))` hangs before application code runs. The [diagnostic](evidence/asyncio_runtime_20261121_yashwanth.json) shows Windows event-loop startup waiting in standard-library socket-pair initialization. Two restricted validation attempts are preserved separately; the final ordinary-PowerShell run passed every check. This closes the laptop-installation and full-suite blocker without relabelling failed attempts.

Separately, [151 tests excluding the four stdio tests](evidence/nonstdio_final_20261121_yashwanth.xml), [coverage](evidence/nonstdio_coverage_20261121_yashwanth.json) and [eight skill scenarios](evidence/skills_20261121_yashwanth_installed.json) passed inside the restricted session. These records supplement the full run. Run future MCP/asyncio checks in ordinary PowerShell.

## Remaining acceptance

A conversational client demonstration, genuine exact-preview human approval, human relevance evaluation, real team contributions and four stage reviews remain pending. The scripted SDK demo does not substitute for them. Live derived features and playlist writes remain gated under the supplied SRS. Real OAuth, vault/isolation and provider-policy decisions remain separate prerequisites. Commit/push authorization does not authorize a merge, release tag, OAuth flow, human approval action or real YouTube write.
