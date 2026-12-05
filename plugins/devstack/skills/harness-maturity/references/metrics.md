# Maturity metrics
Use comparable cohorts/windows, record source and sample size, separate production from sandbox.

- Revert rate = distinct shipped changes reverted for defects / distinct shipped changes in the same cohort with adequate observation time. Record partial rollback and hotfixes separately; planned experiment retirement is not a defect revert.
- Evidence-to-decision latency = elapsed time between first complete decision-ready evidence and recorded decision; report median, p90 if sample allows, count and unresolved items. Never exclude pending decisions without reporting them.
- On-time kill rate = failed-threshold experiments retired by their predetermined deadline / failed-threshold experiments whose deadline has passed. Document missing metrics and approved extensions separately.
- Accepted throughput = work items meeting agreed acceptance checks and receiving required approval per window; separately report shipped count, open inventory, cost, escaped defects and review time.
- If denominator is zero or data missing, report N/A or unknown, not 0% or 100%. Set promotion gates against project baseline and risk tolerance before the pilot; no universal numeric threshold is implied.
