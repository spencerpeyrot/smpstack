# Implementation order and handoff

Keep v0.1.0 immutable. Work on v0.2 in a separate branch. All tasks are pending except research/design artifacts in this package. No future background work implied.

| ID | Deliverable | Dependencies | Done when |
|---|---|---|---|
| F1 | Schema definitions and graph validator | ADRs | rejects cycles, unknown primitives, unauthorized caps, overlapping concurrent writes, missing final verifier, excessive budget |
| F2 | Run state + checkpoint/event writer | F1 | atomic transition, interruption/restart, stale revisions and corrupt log tests |
| F3 | Evidence runner + CI contract | F1 | exact candidate revision, trusted oracle provenance, missing/failing/timeouts and tampering tests |
| F4 | Skill registry and audited imports | F1 | duplicate/version/dependency review; no execution on import; portable inventory hashes |
| F5 | Coordinator and explicit portable execution | F1–F4 | run bounded graph, stop on unmet check or permissions, recovery, concise verdict |
| F6 | Native packaging + client smoke | F4–F5 | local/phone-cloud validation; capability snapshot, graceful degradation |
| F7 | Private pilot benchmark | F3–F6 | matched baseline/treatment runs, independent outcomes and overhead, failures recorded |
| F8 | Native parallel adapter | F7 only if beneficial | safe ownership, isolation, no false independent review; ablation evidence |
| F9 | Reviewed memory promotion | F7 | source-backed lessons, expiration, privacy and regression tests |
| F10 | Release + upgrades | F6–F9 as applicable | managed file hashes, reviewed diffs, rollback, docs, held-out regression gates |

## User input — not needed for F1–F5
When preparing live integration, ask for:
- Existing custom skill folders (including referenced scripts/assets; redact secrets and employer IP unless authorized).
- A representative personal repository or permission to use a synthetic fixture initially. Prefer a private personal repo with tests and realistic feature work.
- Actual Codex local and mobile-cloud smoke run, using the same committed harness; choose model/effort and trial budget when evaluating.

Don't make integration depend on unavailable personal skills; use synthetic fixtures first. No automatic GitHub creation/push, installations on the user's laptop, or paid model calls in this research phase.

## Research due diligence deferred until relevant implementation
Pin upstream commit versions and review actual router/coordinator/permissions source for pstack, OMX, Pi, OpenHands and SWE-agent where interfaces matter. Review licenses if any code or text is adopted. Verify latest Codex plugin/agent schema with native client. Investigate DSPy and Letta only if measured context/optimization bottleneck justifies them. These are targeted follow-ups, not blockers to the portable deterministic core.
