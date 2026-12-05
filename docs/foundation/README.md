# Devstack — research foundation and architecture decision package
**2026-12-05 | Proposed v0.2 design baseline | No runtime claims**

This package supersedes the architectural direction (not the code) of v0.1.0. It is an independent, Codex-first engineering plugin, with a repository-portable baseline. Claude Code is a primary research input, not a dependency. Other backends are optional and deferred. The objective is accepted engineering outcomes per unit of human attention, time and inference expenditure, subject to correctness and safety constraints.

Read in order:
1. `01-research.md` — public research, observed mechanisms, evidence limits.
2. `02-capabilities.md` — comparisons and local/cloud portability.
3. `03-decisions.md` — proposed ADRs, alternatives and falsification conditions.
4. `04-specification.md` — implementation contracts, state and failure handling.
5. `05-evaluation.md` — experiments and release gates.
6. `06-implementation-backlog.md` — ordered next tasks and user integration.

Status: enough evidence to choose a reversible architecture and begin implementation, not enough to declare superiority or live client compatibility. This is a documentation/architecture pass, not a complete source-code audit of every competitor. No source code from competitors copied. No live Codex runs or external benchmarks conducted. v0.1 files inspected locally; no changes made to original v0.1 archive. Public documentation may change; pin versions and verify against actual clients before release.
