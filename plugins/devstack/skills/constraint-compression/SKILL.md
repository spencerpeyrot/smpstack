---
name: constraint-compression
description: "Challenge a delivery estimate or stalled plan by testing a hypothetical 30x shorter deadline and separating real, inherited, and verification constraints."
---

# Constraint compression

1. Establish the baseline estimate and units; label missing estimates unknown. Divide a credible elapsed-time estimate by 30 as a thought experiment, not a commitment. For unknown baselines, use a hypothetical tomorrow deadline and say so.
2. Work backward from the required outcome. Inventory dependencies, critical path, environment and permissions, external wait time, human approvals, verification and rollback. Inspect evidence rather than assuming blockers.
3. Classify each constraint:
   - Real: legal/security approval, customer coordination, data availability, unavoidable run time, or another evidenced limit. Start early where authorized; never bypass.
   - Inherited: process designed for slow human implementation. Propose a reversible alternative, retaining the control's actual purpose.
   - Verification: missing tests, observability, acceptance criteria, confidence or review capacity. Assign a check-building task first.
4. Map independent work, owners, blockers and the minimum proof needed. Run a small authorized feasibility spike where useful; do not manufacture schedule certainty.
5. Give a revised range only if evidence supports it, plus the critical path and external dependencies. If the compressed deadline is impossible, explain what is possible and why.

## Output
Constraint register (constraint, category, evidence, action, owner, blocking relationship), critical path, verification gaps, first executable slice, and experiment stop conditions. Speed serves earlier evidence, not delivery promises.

Source: essay pp. 8–10, 20.
