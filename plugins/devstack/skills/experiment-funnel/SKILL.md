---
name: experiment-funnel
description: "Compare uncertain product or architecture alternatives with working prototypes, staged evidence and predefined elimination thresholds instead of opinion debates."
---

# Experiment funnel

1. Frame one falsifiable question, baseline, user segment, primary success metric, guardrails, budget and stop rule. Identify the cheapest test that can discriminate among options. Pre-register thresholds before observing results; distinguish usability from statistical effect.
2. Generate meaningfully different hypotheses including the current approach. For substantial exploration, consider the essay's illustrative funnel: ten working prototypes, roughly five survivors after dogfooding, five user tests per survivor, two or three small cohort tests, then one controlled A/B test. Scale counts down to the evidence, traffic, risk and budget; do not force a winner or treat five interviews as causal proof.
3. Build authorized sandbox prototypes with realistic interactions; isolate variants, avoid production credentials and persistent user impact. Keep the core reusable and avoid contaminating the baseline. Use `parallel-workstreams` when warranted.
4. Run comparable checks and dogfood; document observations and disqualifiers. Use real user sessions only with authorization, privacy safeguards and actual participants; synthetic evaluation is labeled synthetic. For cohort or A/B tests, require instrumentation, consent/approval as appropriate, exposure limits, rollback, sample-size/power rationale and stopping rules; do not claim significance from underpowered data.
5. Log results and eliminate candidates using preset criteria. Keep inconclusive results distinct from failures. Advance only when evidence justifies it, and recommend a decision without inventing user feedback. Use `experiment-lifecycle` to govern persistence.

## Output
Hypothesis register, prototype links or paths, metric definitions, observed evidence, stage dispositions and next cheapest test. The learning log becomes the spec for the winning direction; unrun stages are explicitly pending.

Source: essay pp. 12–13, 20. Statistical and privacy guardrails are harness extensions.
