# Architecture decision records (proposed)

Each decision is reversible unless explicitly frozen by a later release. Research basis: `01-research.md`. Revisit on model/client change or negative evaluation.

| ID | Decision | Rejected alternative / rationale | Revisit criterion |
|---|---|---|---|
| 001 | Native Codex execution; Devstack is policy/control layer | replacement model loop duplicates native capabilities and may break subscription/cloud path | persistent measured limitation impossible to solve via native APIs |
| 002 | One canonical registry, native and vendored output | divergent distributions cause drift | parity tests fail; fix generator, not fork |
| 003 | Minimal route by default; graph only for complex work | fixed plan/review chains waste attention and tokens | paired evaluations show benefit at comparable budgets |
| 004 | Constrained declarative DAG | executing model-generated workflow code creates unnecessary attack surface | explicit reviewed extension need; keep validation and sandbox |
| 005 | Stable node/action schemas, capability probing | assume all agents and hooks available | adapter version change or probe failure |
| 006 | Candidate revision + oracle digest; trusted CI gate | self-reported tests or mutable worktree are weak evidence | stronger signed provenance justified by actual threat model |
| 007 | Read-only reviewer where enforceable; report self-review otherwise | call same-context review independent | measured review benefit and runtime permits separation |
| 008 | Single scheduler and bounded retry | indefinite Ralph-style loops or competing native goals | evidence of additional useful progress under expanded budget |
| 009 | Append-only local events + explicit Git/export checkpoint | mandatory hosted state service | multi-host handoffs genuinely require concurrency service |
| 010 | Curated memory with evidence, TTL, scope and approval | automatic prompt mutation or raw transcript injection | isolated eval of memory utility and privacy |
| 011 | Disjoint writes, explicit lease, serial fallback | concurrent writers in same repo | integration safety verified with adversarial tests |
| 012 | Protected baseline acceptance + held-out tasks | benchmark-only or subjective self-scoring | independent validation of oracle soundness |
| 013 | No extra API keys, telemetry, deployment, or merge by default | cloud orchestration service required upfront | user authorizes and benefit exceeds operational cost |
| 014 | Ambition mode opt-in for product/strategic work | automatically expand ordinary feature request | user preference and eval support broader trigger |
| 015 | No automatic policy or skill promotion | self-editing graders and instruction feedback loops | never bypass reviewed gate; experiment on candidate policies |

### Existing v0.1 audit
`kit/devstack.py`: heuristic routing accepts explicit classifications; no runtime graph engine. `snapshot()` includes HEAD, tracked diff and status names but not untracked contents. Runner invokes configured commands, does not sandbox them, and uses subprocess timeout without full process-tree guarantee. `evals/README.md`: matched evaluation protocol, not completed model trials. `README.md`: live client setup and compatibility pending. Keep original 18 skills as candidates, not mandatory active instructions. Retain installer conflict protection; add release inventory and managed-file upgrade policy. These are concrete gaps, not hypothetical shortcomings.
