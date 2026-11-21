---
name: brain-refine
description: Refine cited distilled decisions.
---

# brain-refine

Inputs: vault root and inbox notes with provenance. Read index and candidate notes first.

Use `python scripts/knowledge.py refine` to distill inbox notes, merge exact title/source duplicates while preserving their text in the canonical note, archive duplicates, update the index and repair their stale inbox/wiki references. Review semantic duplicates manually: differing sources must retain attribution. Check unrelated links using `python scripts/validate_repository.py`. Record decisions and remaining conflicts in the log. Review the diff in a human-reviewed PR before merge.

Expected output: organized PARA notes, preserved sources, repaired links and a change log. On conflicting evidence retain both views and mark the decision unresolved. Never claim automated organization is human review.

Evaluate: create duplicate notes and a stale link in an isolated vault, run refinement and inspect canonical content/archive/index. See scripts/evaluate_skills.py and docs/evidence/skill_evaluations.json.

Evidence: [distilled note](../../brain/resources/12-workflow.md).
