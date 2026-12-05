---
name: dev-mode
description: "Coordinate a coding task when explicitly invoked or when a substantial implementation requires a workflow. Avoid for ordinary questions."
---

# Dev mode
Treat the user goal as authority; do not expand implementation scope without approval. Read applicable AGENTS.md and inspect the relevant code, tests and git status. Never discard existing work. Choose task kind and risk using the actual evidence, not keywords alone.

If repository kit is present, run `python3 .devstack/devstack.py route --kind KIND --risk RISK` (kinds: tiny, bug, feature, refactor, research, greenfield, optimization; risks: low, medium, high). Add `--uncertain` or `--parallel` only when warranted. This is a recommendation, not an execution engine. Otherwise read the matching section of `references/playbooks.md`. Use the smallest sufficient workflow; a tiny reversible edit only needs a focused check. Read relevant skills only, including approved project skills; do not recursively load the library.

For nontrivial changes establish a short acceptance contract and baseline before editing. Proceed autonomously inside the user-approved scope, using safe reversible edits. Ask only for consequential ambiguities or approval for external effects, sensitive access, destructive changes or unapproved scope. If native parallel agents are available, use them only for independent bounded work with ownership; otherwise execute sequentially. Never simulate an independent reviewer and call it independent.

Run relevant checks, including the repository's trusted verification command if configured. Fix failures within the original scope and budget; after two unsuccessful repair cycles with the same failure, stop and diagnose rather than loop. Never weaken tests, disable gates or claim unrun checks passed. For complex work save a concise handoff and decisions in project-approved locations. Return change summary, acceptance evidence, unrun checks, residual risks and status. Do not merge, deploy or push unless separately authorized.

When asked for strategic exploration, use ambition-sprint or product-reinvention to propose larger options without silently building them.

## Durable workflow (v0.2 portable kit)
For substantial, multi-session or high-risk work, when the project has a separately reviewed acceptance oracle and the user has authorized task-branch commits, use `.devstack/engine.py` following `.devstack/ENGINE.md`. Pin the contract and oracle, generate a starter graph (`plan`) or propose a bounded custom DAG, then validate/init. Execute only ready nodes; record lease and truthful outcomes, checkpoint before interruption. The verifier must execute via `verify` against the clean committed candidate; do not self-report a verifier pass. Do not author or weaken the pinned oracle to pass. If the oracle or required permission is absent, continue with scoped advisory work where safe and disclose that revision-bound acceptance is unavailable. Manual nodes are not independent review; do not invent native worker calls. Do not use the durable engine for trivial tasks unless requested. Local `VERIFIED` is evidence of pinned checks, not merge approval. Protect gates with independent CI.

## Optional isolated worker batch
For an authorized independent multi-file write node, use `.devstack/parallel.py` with `.devstack/PARALLEL.md` only when distinct workers and non-overlapping scopes are justified. Use actual native delegation if available, otherwise operate sequentially; do not claim the tool launches agents. Stop workers before collecting; review the integrated commit and explicitly adopt it on the task branch only within authorized scope. Run the parent review and pinned oracle afterwards.

## Optional authorized headless execution (v0.4)
If the user explicitly requests unattended model execution and approves the candidate scope, separate oracle and usage budgets, use `.devstack/autonomous.py` only in a trusted environment with an authenticated compatible Codex CLI. Follow `.devstack/AUTONOMOUS.md`. The driver creates independent clones, invokes separate build/review sessions and checks the committed candidate; it does not modify the source or adopt the result automatically. Never launch it from a child session (`DEVSTACK_CHILD=1`), bypass sandbox/approval, or substitute it for native cloud capabilities that are unavailable. A test double does not validate live model behavior. Otherwise stay in the portable workflow.

## Reviewed learning and external acceptance (v0.5)
If a trusted project memory store is available, retrieve only approved lessons for relevant tags; confirm they still apply. Use `.devstack/MEMORY.md` for proposing evidence-referenced lessons and leave approval to the designated reviewer. Do not auto-promote memory, skills or new instructions. Report externally governed acceptance separately from advisory local checks; see `.devstack/ACCEPTANCE.md`. Never claim protected CI unless it actually ran under the trusted configuration.
