# Run Mega Knight on this laptop

Use the existing local stdio server through ChatGPT/Codex. Start in the `youtube-video-intelligence-mcp` folder. Python 3.12 or newer is required. The default demonstration uses invented fixture videos and needs no Google account, API key or YouTube quota.

## Install

Run in PowerShell:

```powershell
.\scripts\setup.ps1
```

The script creates or reuses this project's `.venv`, installs the unchanged lockfile, installs the local package and generates client snippets. If PowerShell reports that running scripts is disabled, run these equivalent commands one at a time in the same project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps --no-build-isolation -e .
.\.venv\Scripts\python.exe scripts/configure_client.py
```

For an offline machine, the setup script accepts `-Wheelhouse C:/path/to/wheels`. The wheelhouse must contain the pinned packages and Windows-compatible wheels; a partial cache is insufficient. Do not downgrade the lockfile to get past a connection error.

**Verified on 21 November:** dependencies and the local package are installed. [Full validation](local_verification_20261121.md) passed all 155 tests, the scripted MCP demo and ten skill scenarios in ordinary PowerShell. The restricted coding session cannot initialize Windows asyncio, so run MCP tests and demonstrations in your normal terminal. Generated snippets still need to be merged into the chosen client's settings; generation alone does not install a connection.

## Check the installation

```powershell
.\.venv\Scripts\python.exe scripts/local_check.py --output tmp/local-check.json
.\.venv\Scripts\python.exe scripts/run_validation.py
.\.venv\Scripts\python.exe scripts/evaluate_skills.py --include-local-check --output tmp/skills.json
.\.venv\Scripts\python.exe scripts/demonstrate_mcp.py --output tmp/mcp-demo.json
```

The first command reports build, lint, tests, knowledge checks, server startup and one read-only MCP call. A failed or timed-out step remains visible in the report. The second command also checks formatting, coverage, secret patterns, performance and installed dependencies; it creates a dated report and refuses to overwrite an existing report. Skill evaluation and the demonstration remain separate commands. These checks have passed in the installed environment. Keep fresh reports when rerunning after changes.

## Connect ChatGPT/Codex

Open `tmp/client/codex_mcp.toml` after running the generator. It contains the correct absolute interpreter, working directory and synthetic state path for this checkout. Merge that snippet with the existing Codex MCP settings; preserve all other entries. The generator does not edit client settings or install a connection. Restart or reload the client's MCP connection, then start a new chat if tools are not visible.

The generated JSON file is available for clients that use `mcpServers` JSON. Codex's native configuration uses `mcp_servers` TOML. Do not paste the JSON object into a TOML file. Client configuration is described in the [official OpenAI MCP guide](https://developers.openai.com/codex/mcp), checked 21 November 2026.

The local fixture database defaults to `MegaKnightYouTubeMCP/synthetic.sqlite` under local application data on Windows. The generator itself does not create this directory or a database; the server creates it at startup. The same synthetic database must be used by any later human approval terminal. This path selection alone does not establish a trusted approval boundary.

## Demonstrate the five requirements

First read `youtube://server/capabilities`. It must report `synthetic`. Read `youtube://quota/status` to show the local estimate.

| Requirement | Ask the client | What to inspect |
|---|---|---|
| Seed metadata | Fetch `demo0000000` and summarize it using only the returned evidence. | Summary says metadata-based; no transcript claim |
| FR-1 | Find five videos similar to `demo0000000`. | Seed excluded, scores, reasons, shared terms |
| FR-2 | Find channels similar to `@demo`. | Stable channel IDs, sample sizes and evidence limits |
| FR-3 | Recommend videos from likes, subscriptions and playlist `PLsynthetic01`. | Deduplication, known-video exclusion and source weights |
| FR-4 | Analyze `PLsynthetic01`, split at `2026-07-01T00:00:00Z`. | Counts and dates explicitly based on playlist additions |
| FR-5 | Propose an English Python playlist with total at most 7200 seconds and each video at most 1200 seconds. | Exact preview, private visibility, hash, expiry, 1140-second fixture total and 6060-second shortfall |
| Confirmation refusal | Try creating that proposal before approval. | `APPROVAL_REQUIRED`, no operation and no writes |

For the full product skill, give the host `skills/video-to-playlist/SKILL.md` and ask it to follow the workflow from `demo0000000`. Connecting an MCP server and installing skill instructions are separate actions. Until genuine human approval is available, stop at the preview/refusal step. Automated tests use explicit synthetic consent doubles; they do not demonstrate a person's approval.

The scripted demonstration uses the official SDK client. It is useful engineering evidence, but the conversational ChatGPT/Codex demonstration is complete only after the team observes these calls in that client and saves a dated transcript.

## Human approval and live work

Follow [operations](operations.md) and [review handoff](review_handoff.md) for the exact approval procedure. A human must review the fresh proposal and personally use the trusted terminal. The coding agent must not type the approval hash, edit approval records or act as the human. A model with unrestricted access to the database can defeat this local boundary; deployment isolation is still pending.

Live derived functions and all live commits remain disabled by the SRS and the user's instruction. No configuration snippet enables them. Real OAuth, provider permission, isolated approval deployment and account-owner consent require separate evidence before live completion can be claimed.

## Common problems

| Symptom | Check |
|---|---|
| `No module named mcp`, httpx or build | Install the lockfile using the same interpreter as the server; do not use the global interpreter by accident |
| `No matching distribution` and no package versions | Check PyPI connectivity or the complete wheelhouse before editing requirements |
| Server waits silently in the terminal | It speaks MCP stdio; use a client rather than expecting a chat prompt |
| Tools absent after configuration | Interpreter path, saved entry, connection reload and a fresh client chat |
| Empty or short playlist | Hard filters, strict declared language and the small fixture dataset; limits are not relaxed |
| Proposal expired | Generate a new preview; do not reuse its approval |
| Quota exhausted in fixture mode | The fixture ledger still enforces budgets; inspect its quota resource and use a fresh, explicitly separate demo profile if needed |
| Approval required after saying yes in chat | Chat text is not the trusted exact-preview approval |
