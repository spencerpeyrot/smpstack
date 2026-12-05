---
name: harness-maturity
description: "Audit an agent development harness for 2x/5x/10x/100x readiness, measure verification and decision bottlenecks, and recommend the next infrastructure investment."
---

# Harness maturity

1. Inspect actual repo/CI/orchestration/eval/release configuration, recent run evidence and approval practices; distinguish installed capability from demonstrated behavior. If data is absent, report unknown rather than assume maturity.
2. Evaluate each rung: 2x: well-defined tasks, local checks and reviewed diffs; 5x: isolated parallel work, per-branch CI, preview and evidence handoffs; 10x: automated requirement checks, evals, regression/performance/contract gates, flags/rollbacks and written success criteria; 100x: trustworthy cohort metrics, preset thresholds/kill dates, frequent decisions and demonstrated retirement. A higher rung requires lower-rung controls or demonstrated equivalents. Multipliers are conceptual, not measured gains.
3. Measure over a stated comparable time window using `references/metrics.md`. At minimum: change revert rate, elapsed evidence-to-decision time and share of failed-threshold experiments actually retired by deadline. Record denominator, sample size, missingness and attribution; do not treat zero events or no data as perfect performance. Also track work awaiting decision and accepted throughput/cost where available.
4. If reversions or escaped defects climb, halt increased parallelism/scope and investigate root causes; strengthen checks before scaling. Review volume, collisions, external approvals and human attention. Pick the one highest-leverage bottleneck, not another redundant tool.
5. Recommend a bounded improvement and measurable proof of readiness. Use `ambition-sprint` for a new ambitious pilot, or the specific skill for the identified gap. Do not silently change CI or harness settings.

## Output
Evidence-backed rung assessment, metrics and unknowns, blocker ranking, next investment and a testable promotion gate. State current limitations and which checks were actually inspected/run.

Source: essay pp. 16–21. Metric denominators and readiness audit are harness extensions.
