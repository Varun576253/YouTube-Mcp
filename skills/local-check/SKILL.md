---
name: local-check
description: Build test and smoke-check baseline.
---

# local-check

Inputs: project root and installed environment. Run `python scripts/local_check.py --output docs/evidence/local_check.json`. The script executes build, lint, tests, knowledge checks, starts a real stdio server through the official SDK and invokes read-only get_video on a synthetic fixture.

Report each exact command/exit code, server start and fetch result independently. A failed step must remain failed even if later steps pass. The server uses an isolated temporary database and synthetic mode. Never run auth/approval or live writes. Missing dependencies require setup instructions, not a false pass.

Expected output: step-by-step pass/fail and a machine-readable report. Evaluate a healthy project and an isolated directory missing build/test/configuration files. See scripts/evaluate_skills.py and docs/evidence/skill_evaluations.json. This evaluates execution; a human still reviews each stage.

Evidence: [distilled note](../../brain/resources/12-workflow.md).
