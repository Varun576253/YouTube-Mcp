# Current laptop setup

The historical installed connection described below belongs to the original developer machine. Use [the current runbook](run_on_this_laptop.md) for the live and fixture client snippets.

# Setup, privacy and recovery

Use Python 3.12. A local OS account needs a private state directory outside the repository and OneDrive/shared folders. Keep the trusted terminal and write credential outside the model's shell and filesystem access. The live MCP server prepares proposals with the read credential and reads operation status. Only the human-operated terminal runs `youtube-approve approve` to create a live playlist. Unrestricted model access to the OS credential store or trusted runtime defeats this boundary. Synthetic tests use temporary ledgers and synthetic consent doubles.

PowerShell clean setup:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe scripts/local_check.py --output docs/evidence/local_check.json
```

If `py` is unavailable, use an installed Python 3.12 executable by absolute path. The current session used the existing `.venv/Scripts/python.exe`; bare `python` was unavailable in its PowerShell PATH. The lock was compiled on Windows, with explicit platform markers for Windows packages and pinned SecretStorage/jeepney supplements for Linux. Linux installation is specified in CI but has not been run on this Windows host. Never regenerate the lock and silently discard these platform supplements.

Example MCP host configuration (adjust absolute executable, cwd and private ledger paths):

```json
{
  "mcpServers": {
    "youtube-intelligence": {
      "command": "C:/Users/varun/OneDrive/Documents/ChatGPT/SE_Lab/.venv/Scripts/python.exe",
      "args": ["-m", "youtube_mcp.server"],
      "cwd": "C:/Users/varun/OneDrive/Documents/ChatGPT/SE_Lab",
      "env": {
        "YOUTUBE_MCP_LIVE": "0",
        "YOUTUBE_MCP_DB": "C:/PRIVATE-LOCAL-STATE/youtube-synthetic.sqlite"
      }
    }
  }
}
```

Some hosts do not support `cwd`; the editable install and absolute interpreter make source discovery independent of cwd. The exact host-specific JSON placement must be verified with the chosen host. Stdio is a protocol, not a terminal chat UI. Diagnostics go to stderr and contain only request ID, operation, elapsed time, attempted quota and outcome. Remote strings are untrusted; the terminal preview JSON escapes control characters.

For an independently authorized read-only live test, the human operator configures their Google project, enables YouTube Data API v3, creates a Desktop OAuth client, and places its JSON outside source/model-accessible paths. The trusted operator runs `youtube-approve auth --account PROFILE --client-secrets C:/PRIVATE/client.json`. The installed-app flow uses explicit PKCE, library state validation, a 127.0.0.1 loopback listener and 180-second timeout. Credentials and authenticated YouTube channel ID go into the OS keyring. Supported auth storage is Windows Credential Manager, macOS Keychain or Linux SecretService; no plaintext fallback. External Testing refresh tokens may expire after seven days; reauthorization is expected. Browser OAuth and OS-vault integration have only mocked tests here.

Read-only OAuth is requested first. `auth --write` requests additional `youtube.force-ssl` consent and stores the resulting credential under a separate vault entry for the same verified channel. Live MCP uses `YOUTUBE_MCP_LIVE=1` and `YOUTUBE_MCP_ACCOUNT`. Playlist previews search the official API in YouTube's relevance order, show watch links, and bind the exact selection to the verified channel. Local similarity scores and derived library tools stay gated for live data. The terminal rechecks channel binding, write scope, and video metadata, claims the operation once, writes the private playlist, and verifies its order and contents. The read-only smoke script remains available independently.

Human synthetic demonstration only: after independently inspecting the preview, the human may run `youtube-approve approve PROPOSAL_ID --account synthetic-account` in their trusted terminal. The command requires a TTY and the exact hash. `youtube-approve reject PROPOSAL_ID` records rejection; revision requires a new proposal. Rejected, expired, altered, foreign-profile and consumed approvals cannot create another operation. Approval consumption and operation claim are atomic. The agent has not performed any real terminal approval.

On an ambiguous create/insert, get_operation_status returns known progress. Never replay remote writes, infer that a timeout means failure, or automatically delete a partially populated playlist. Inspect the account through YouTube and document reconciliation before any new approved proposal. An interrupted `creating` record may be uncertain even without a remote playlist ID. Status reads warn about interruption and classify it as needs_reconciliation after the sixty-second workflow bound. A repeated operation ID returns the known ledger state even if its preview has expired. A second operation ID cannot reuse consumed approval.

Metadata cache keys include profile and mode, have a 24-hour TTL and incur no new API cost on a hit. Libraries are not persistently cached or snapshotted. Proposals expire after fifteen minutes and their metadata is purged after at most a further 24 hours on startup/access. Dormant databases require operator lifecycle scheduling/deletion. Minimal operation identifiers and outcomes remain until deletion. SQLite secure_delete is enabled for logical deletions. `youtube-approve delete-data --account PROFILE` removes that profile's local data and credentials, preserving other profiles and the shared quota estimate. This does not delete anything on YouTube; consent revocation through Google is separate. Detected auth failure removes cached/profile data and stops that request.

On POSIX systems newly created state directories/files receive 0700/0600 permissions. Existing parent directories retain their permissions; select a private directory for deployment. Windows ACL configuration is an operator deployment requirement, not established by chmod or by this agent. Backups, OneDrive, OS compromise and a host with unrestricted shell access remain outside the local trust boundary. Do not store private state in this project directory.

Quota configuration: YOUTUBE_MCP_GENERAL_LIMIT=10000, YOUTUBE_MCP_SEARCH_LIMIT=100, YOUTUBE_MCP_COST_VERSION, and YOUTUBE_MCP_COST_MAP JSON with read_unit/search_call/write_unit (default 1/1/50, positive integers). Reserve bounded costs atomically before I/O, charge each attempted request, release unused capacity, and reset by Pacific calendar day. Upstream quotaExceeded stops later workflows across process restarts until the daily reset. Usage by other applications is invisible. No retries are currently made; an operator can try a fresh safe read later. Transport timeouts use remaining workflow time capped at thirty seconds; workflows have thirty-second read / sixty-second write budgets. Human confirmation is outside these deadlines.

The [separate live workflow](../.github/workflows/live-read.yml) is disabled until an operator provisions a protected `live-read` environment, a dedicated `youtube-read-vault` self-hosted runner and LIVE_READ_ENABLED=yes. Store credentials in that runner's OS vault, never in the repository. Configure SMOKE_ACCOUNT, SMOKE_VIDEO and a private persistent SMOKE_LEDGER_PATH. Only trusted default-branch code may run on this runner. The script caps general units at five per Pacific day and searches at zero; it has no derived-analysis or mutation path. A disabled/skipped workflow is blocked, never live-test success.


## Installed Codex connection

On 2026-11-09, `codex mcp add youtube-intelligence-synthetic --env YOUTUBE_MCP_LIVE=0 --env YOUTUBE_MCP_DB=C:/Users/varun/.youtube-mcp/synthetic-client.sqlite -- C:/Users/varun/OneDrive/Documents/ChatGPT/SE_Lab/.venv/Scripts/python.exe -m youtube_mcp.server` registered the local server. `codex mcp get youtube-intelligence-synthetic --json` verified the saved configuration. A connection using exactly that configuration exposed eight tools and returned demo0000000 metadata. [Connection evidence](evidence/codex_connection.json) distinguishes this SDK-driven connection test from a conversational desktop-host demonstration. Reload the Codex MCP tools/reopen the client before attempting the demo in an existing chat. No live mode, human approval or account write was performed.
