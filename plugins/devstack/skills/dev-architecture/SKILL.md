---
name: dev-architecture
description: "Design a cross-module feature, significant refactor or new system where interfaces and tradeoffs need explicit decisions."
---

# Architecture
Start with user-visible outcomes and constraints. Map current boundaries, failure modes, data ownership and migration compatibility. Compare at least two feasible designs when tradeoffs matter, including a minimal alternative; select based on evidence, complexity, maintenance, security and reversibility. Define interfaces, acceptance checks, rollout and rollback. Use an architecture decision record only for durable consequential decisions. Do not implement speculative extras. For independent workstreams specify dependency order and nonoverlapping ownership.
