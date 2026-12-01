# Live check release gate

The [scheduled/manual live metadata workflow](../.github/workflows/live-read.yml) now exists, disabled until an operator provisions the protected environment, OS-vault runner and explicit read authorization. It is read-only, with zero searches and at most five general units per Pacific day; no derived-analysis or playlist-write path exists. See [operations](operations.md) for setup and persistent quota ledger requirements. A skipped/unconfigured job is blocked, not live evidence.

Derived workflows remain hard-gated pending provider-policy resolution under III.E.4.h/III.L. All account commits remain hard-gated pending policy permission, actual channel authorization, isolated human approval deployment and human release review. Granting OAuth write scopes cannot bypass the gate. No live API request or account mutation was performed in this implementation session; live adapter validation uses HTTP mocks. Do not represent fixture results as live API success.
