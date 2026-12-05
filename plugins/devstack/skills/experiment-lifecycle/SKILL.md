---
name: experiment-lifecycle
description: "Set up or review a temporary feature experiment with success thresholds, kill date, owner, limited exposure and a reversible cleanup plan."
---

# Experiment lifecycle

1. Before launch, record hypothesis, baseline, cohort, metric definitions and thresholds, guardrails, data sufficiency, start date, decision/kill date and responsible owner. The author gives an illustrative 15% weekly adoption among requesters after 30 days, not a universal threshold. Choose metrics for this feature.
2. Estimate ongoing maintenance: support, documentation, security, dependencies, data retention and operational cost. Compare learning value with long-term commitments. Agree on a limited exposure and feature flag with safe defaults, observability and rollback; use `release-decision` for approval.
3. Define default disposition as retirement if no evidence-backed keep decision is approved by the kill date. Predefine how to disable, remove code and flags, remove or retain data lawfully, migrate affected users, update docs and confirm cleanup. Do not delete customer data or change live systems without authorization.
4. At review time, retrieve real metrics, dates and incidents. Compare with the original thresholds; do not move goalposts. Recommend KEEP, ITERATE (new dated experiment), KILL or INCONCLUSIVE (default retire unless extension approved). Record owner, evidence and action due date.
5. Execute only authorized disable/cleanup actions; verify rollback, dependencies, user impact and documentation. A reminder or deadline in a Markdown file is not automation; use the existing scheduler if explicitly authorized, otherwise identify the manual owner.

## Output
Fill `references/experiment-record.md`; distinguish proposed disposition, approved decision and actual execution. Track on-time retirement and remaining obligations.

Source: essay pp. 14–15, 18–19.
