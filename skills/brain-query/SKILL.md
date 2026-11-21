---
name: brain-query
description: Answer from cited brain notes.
---

# brain-query

Inputs: question and vault. Read brain/index.md, then retrieve supporting notes with `python scripts/knowledge.py query --question "QUESTION"`.

Answer from the actual cited note text. Distinguish requirements, proposed designs, tested code and external decisions. Cite note paths; inspect linked ADR/tests before claiming implementation. Draft SRS/ADR additions only when requested and preserve the established baseline. Missing evidence produces an explicit insufficient-evidence answer. Retrieval overlap alone does not establish the answer. In particular, the live derived-data gate is unresolved and no human reviews or live success may be inferred.

Expected output: concise answer or draft with citations and explicit unknowns. Evaluate supported policy questions and unsupported questions; verify no evidence is fabricated. See scripts/evaluate_skills.py and docs/evidence/skill_evaluations.json.

Evidence: [distilled note](../../brain/resources/04-policy.md).
