---
name: release-decision
description: "Review a candidate revision for safe exposure or shipment using verification evidence, risk, product value, rollback and explicit approval boundaries."
---

# Release decision

1. Identify exact candidate revision, changes, baseline, target environment, risk, approval requirements and acceptance contract. Inspect actual test/eval artifacts and independently reproduce critical checks when feasible. Run `verification-first` if the contract or evidence is missing.
2. Separate correctness from value. Review product/user impact, telemetry, maintenance, security/privacy, data migrations, accessibility and downstream dependencies as relevant. Include support/docs/sales/legal dependencies for user-facing changes.
3. Choose the smallest useful exposure: preview, disabled flag, sandbox, shadow traffic, authorized canary, staged rollout, or no release. Define exposure cohort, monitoring metrics, alarm thresholds, stop condition, rollback mechanism and rollback proof. For migrations, verify compatibility and recoverability; do not assume code revert restores data.
4. Return HOLD when required evidence is missing, REJECT when a required gate fails, READY FOR APPROVAL when checks pass and approval remains, or READY WITHIN AUTHORIZED SCOPE if all gates and authorization are satisfied. Do not claim deployed without observed deployment evidence.
5. If user/harness explicitly authorizes rollout, follow existing release procedures and verify actual revision/environment and telemetry. Stop or roll back per authorized policy; never bypass protected branches or required approvals. Keep staged work visible until decided.

## Output
Evidence packet: revision, check summary (PASS/FAIL/BLOCKED/NOT RUN/N/A), user value, residual risks, exposure/rollback, decision and approval owner. Report actual rollout outcome separately. A fresh reviewer is preferred for high-risk changes; human judgment remains accountable.

Source: essay pp. 5–6, 11, 16–18.
