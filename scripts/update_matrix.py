"""Regenerate requirement IDs and evidence links without fabricating remote history."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
docs = ROOT / "docs"
remote_file = docs / "remote_links.json"
remote = json.loads(remote_file.read_text(encoding="utf8")) if remote_file.exists() else {}
srs = (docs / "software_requirements.md").read_text(encoding="utf-8-sig")
ids = list(dict.fromkeys(re.findall(r"(?m)^((?:FR-\d|SUP-[A-Z]+)\.\d+|NFR-[A-Z]+\d+|DATA-\d+)\b", srs)))
ids += [f"SK-{i:02d}" for i in range(1, 6)]
ids += [
    (f"BR-{i:02d}" if p == "BR" else f"{p}-{i}")
    for p, n in [("SE", 7), ("SB", 6), ("TQ", 8), ("BR", 6)]
    for i in range(1, n + 1)
]


def mapping(identifier):
    if identifier.startswith("FR-1"):
        return (
            "03",
            "test_core.py",
            "video-to-playlist",
            "03-ranking",
            "Implemented/tested locally; live blocked",
        )
    if identifier.startswith("FR-2"):
        return (
            "03",
            "test_regressions.py",
            "brain-query",
            "02-official-api",
            "Implemented/tested locally; live blocked; human relevance review pending",
        )
    if identifier.startswith("FR-3"):
        return (
            "04",
            "test_regressions.py",
            "video-to-playlist",
            "01-scope",
            "Implemented/tested locally; live blocked",
        )
    if identifier.startswith("FR-4"):
        return (
            "04",
            "test_regressions.py",
            "brain-query",
            "09-timestamps",
            "Supported periods implemented/tested; absent snapshots reported; live blocked",
        )
    if identifier.startswith("FR-5"):
        return (
            "05",
            "test_regressions.py",
            "video-to-playlist",
            "07-approval",
            "Implemented/tested with synthetic consent; real approval/live blocked",
        )
    if identifier.startswith("SUP-AUTH"):
        return (
            "05",
            "test_cli_responses.py",
            "local-check",
            "06-oauth",
            "Implemented/mocked tests; actual browser/vault deployment pending",
        )
    if identifier.startswith("SUP-QUOTA"):
        return (
            "06",
            "test_provider.py",
            "local-check",
            "05-quota",
            "Implemented/tested; actual project allocations pending",
        )
    if identifier.startswith("SK-"):
        skill = ["video-to-playlist", "local-check", "brain-ingest", "brain-refine", "brain-query"][
            int(identifier[-2:]) - 1
        ]
        return (
            "07",
            "test_skills.py",
            skill,
            "12-workflow",
            "Implemented; executed workflow harness; human stage evaluation pending",
        )
    if identifier.startswith(("SE-", "SB-")):
        return (
            "07",
            "test_skills.py",
            "brain-refine",
            "12-workflow",
            "Local artifacts implemented; real team/issues/PRs/reviews pending",
        )
    if identifier.startswith("TQ-"):
        return (
            "06",
            "test_mcp.py",
            "local-check",
            "12-workflow",
            "Local tests/workflows implemented; hosted CI/live/stage submissions pending",
        )
    if identifier.startswith("DATA"):
        return (
            "05",
            "test_regressions.py",
            "local-check",
            "11-retention",
            "Implemented/local tests; dormant-file lifecycle and deployed ACL review pending",
        )
    if identifier == "BR-06":
        return (
            "08",
            "test_core.py",
            "brain-query",
            "04-policy",
            "Gate implemented/tested; provider permission externally blocked",
        )
    return (
        "06",
        "test_cli_responses.py",
        "local-check",
        "12-workflow",
        "Implemented and locally tested; see evidence limits below",
    )


initial = [
    "# Initial requirement gap checklist",
    "",
    "Audit findings from the initial 2026-11-09 source/document inspection. The first attempted checklist write did not persist; this file reconstructs those findings transparently. Current closure/evidence is in completion_matrix.md. No earlier test count or human acceptance is assumed.",
    "",
    "| Requirement | Initial finding / verification needed | Initial state |",
    "|---|---|---|",
]
matrix = [
    "# Completion matrix - 2026-11-09",
    "",
    "This is a local evidence matrix, not a completed live release. All issue/PR IDs are **planned placeholders** in [work items](work_items.md). See [validation](validation.md), [stage reviews](stage_reviews.md), [deviations](deviations.md) and the [initial audit](gap_checklist.md). Human review and hosted CI remain pending.",
    "",
    "| Requirement | Implementation / testing / blocker state | Planned issue -> PR | Test entry point | Skill | Brain note |",
    "|---|---|---|---|---|---|",
]
trace = [
    "# Requirement traceability",
    "",
    "All ISSUE/PR IDs are **planned placeholders**, not GitHub objects. Actual contributor assignments, remote PRs, independent human review and hosted CI are pending. Codex (AI) performed this local implementation session. See [work items](work_items.md) and [completion matrix](completion_matrix.md).",
    "",
    "| Requirement | Planned issue -> PR | Code/evidence | Test | Skill | Brain |",
    "|---|---|---|---|---|---|",
]
for identifier in ids:
    issue, test, skill, note, status = mapping(identifier)
    if identifier == "NFR-Q03":
        status = (
            "Windows and Ubuntu/Python 3.12 setup/SDK tested; hosted CI and named conversational host pending"
        )
    if identifier == "NFR-Q02":
        status = "Coverage measured/enforced locally and configured in CI; see validation"
    if identifier == "NFR-P01":
        status = "Measured 30-run local ranking/cache profile; see performance.json"
    if identifier in {"NFR-SEC04", "NFR-SAFE01"}:
        status += "; Windows ACL / isolated human boundary externally pending"
    if identifier == "TQ-5":
        status = (
            "Offline CI and separate scheduled capped live job implemented; hosted runs/provisioning blocked"
        )
    if identifier == "TQ-7":
        status = "Five-skill behavior harness executed; future stage reevaluations/human acceptance pending"
    if identifier in {"SB-5", "SB-6"}:
        status = "Pending real team commits and human-reviewed PR history; not fabricated"
    if remote:
        status = status.replace(
            "real team/issues/PRs/reviews pending",
            "actual issue/PR links present; independent human/team reviews pending",
        )
        if remote.get("ci", {}).get("status") == "success":
            status = status.replace(
                "hosted CI and named conversational host pending",
                "hosted CI passed; named conversational host pending",
            )
            status = status.replace(
                "hosted CI/live/stage submissions pending",
                "hosted offline CI passed; live/stage acceptance pending",
            )
            if identifier == "TQ-5":
                status = "Offline hosted CI passed; separate capped live workflow exists but remains unprovisioned/blocked"
    actual = remote.get("work_items", {}).get(issue)
    review = remote.get("pull_request")
    item = f"[#{actual['number']}]({actual['url']})" if actual else f"[planned ISSUE-{issue}](work_items.md)"
    item += " -> " + (f"[PR #{review['number']}]({review['url']})" if review else "PR pending creation")
    tests = f"[{test}](../tests/{test})"
    skills = f"[{skill}](../skills/{skill}/SKILL.md)"
    notes = f"[{note}](../brain/resources/{note}.md)"
    matrix.append(f"| {identifier} | {status} | {item} | {tests} | {skills} | {notes} |")
    code = (
        "[service](../src/youtube_mcp/service.py)"
        if identifier.startswith(("FR-", "SUP-QUOTA"))
        else "[evidence](validation.md)"
    )
    trace.append(f"| {identifier} | {item} | {code} | {tests} | {skills} | {notes} |")
    gap = {
        "03": "Verify parsing/ranking/E2E; missing source-channel sample and coverage",
        "04": "Verify authorized signals/dedup/dates; add source normalization and period evidence",
        "05": "Verify exact approval/revalidation/replay; fix identity binding and scoped deletion",
        "06": "Verify quotas/negative cases/security; missing complete envelope and executed evidence",
        "07": "Inspect artifacts and run actual skill workflows; process/review evidence incomplete",
        "08": "Resolve policy and trusted deployment; do not enable live features",
    }[issue]
    initial.append(f"| {identifier} | {gap} | Unverified at audit |")

matrix += [
    "",
    "## Evidence limits",
    "",
    "- All FR1..5 also have actual stdio assertions in tests/test_mcp.py. Provider OAuth and failures are mocked; no Google account was used.",
    "- Coverage gates require >=80% overall lines and >=90% branches in models/service/store/CLI. Direct adapter tests cover server code; child stdio behavior is separately asserted.",
    "- Performance evidence is the recorded local Windows/SQLite-memory profile, not a claim about every laptop.",
    "- Human ranking labels and TBD-06 relevance acceptance are pending; no educational correctness is claimed.",
    "- SUP-AUTH requires actual browser/OS-vault verification. PKCE/state use the official installed-app library; configuration is mocked in tests.",
    "- DATA sweeps run on startup/access; dormant files/backups need operator lifecycle controls. No persistent snapshots are collected.",
    "- SE/SB process obligations require real contributors, issues/PRs, human review, hosted CI and release tag; local files do not establish history.",
    "- Live derived features and commits remain blocked under TBD-04 and deployment isolation. Basic read-only live adapter/job exists without live evidence.",
    "- Stage reviews are engineering self-review; structural skill checks and executed harness results are distinct from human acceptance.",
    "",
    "Details: [API](api.md), [operations](operations.md), [demo](demo.md), [defects](defects.md).",
]
(docs / "gap_checklist.md").write_text("\n".join(initial) + "\n", encoding="utf8")
if remote:
    matrix[2] = (
        "Current implementation and evidence are linked to real GitHub issues and the review PR when present. [Work items](work_items.md), [validation](validation.md) and [stage reviews](stage_reviews.md) distinguish actual execution from pending human acceptance. Live release remains blocked."
    )
    trace[2] = (
        "Issues below are real GitHub objects created for this delivery. One review PR contains the implementation and evidence; original planned PR-01..08 identifiers are not eight historical PRs. Codex (AI) prepared changes, @Varun576253 owns the project, and independent human stage review remains pending."
    )
    matrix[4] = matrix[4].replace("Planned issue -> PR", "Actual issue -> review PR")
    trace[4] = trace[4].replace("Planned issue -> PR", "Actual issue -> review PR")
    matrix = [
        line.replace(
            "Human review and hosted CI remain pending.",
            "Hosted CI evidence is recorded; independent human review remains pending.",
        )
        for line in matrix
    ]
(docs / "completion_matrix.md").write_text("\n".join(matrix) + "\n", encoding="utf8")
(docs / "traceability.md").write_text("\n".join(trace) + "\n", encoding="utf8")
print(f"Updated {len(ids)} requirement rows in gap/completion/traceability matrices.")
