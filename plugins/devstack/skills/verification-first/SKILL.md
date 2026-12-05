---
name: verification-first
description: "Define executable acceptance checks and evidence gates before implementing or scaling a feature, agent pipeline, or risky change."
---

# Verification first

1. Inspect repo instructions, CI, existing test patterns, baselines, failure history and relevant contracts. Define the user-visible outcome and non-goals. Classify risk by impact, reversibility, permissions, data exposure and verification difficulty.
2. Create a check matrix mapping each requirement and failure mode to an independent oracle: unit/integration/contract/E2E tests, type/lint, fixtures, negative cases, security/privacy, visual/accessibility, performance/cost or model evals as relevant. Use real or representative safe fixtures; record what mocks cannot prove.
3. Establish a baseline and, for bug fixes, a reproducible failing regression when possible. Define thresholds before implementation; record source, sample size, tolerance, and owner. Do not relax checks to make changes pass. Require explicit approval for a changed acceptance contract.
4. Build missing diagnostic and candidate regression checks as part of the work. Leave independent acceptance and its thresholds with the designated verifier owner. Prefer deterministic oracles; for LLM tasks, use held-out cases, frozen rubric/model version, calibrated judge and human spot checks on high-risk examples. Test both positive and adversarial cases. Avoid leakage or grading with only the generating model.
5. Execute the applicable checks against the actual candidate revision, preserving commands, exit status, artifact paths and measured values. Mark each PASS, FAIL, BLOCKED, NOT RUN or NOT APPLICABLE with reason; never infer a pass from code inspection or an agent report alone.
6. Where possible, use a fresh reviewer or separate context for high-risk changes; re-run critical checks at integration. For runtime-sensitive changes require safe exposure and rollback via `release-decision`.

## Output
A verification contract (use `references/check-matrix.md`), baseline, run evidence, residual risks, and status: VERIFIED only for the stated scope with all mandatory checks passing; otherwise BLOCKED or FAILED. A test pass alone is not proof of product value or permission to ship.

Source: essay pp. 3–6, 18–19. Specific oracles and statuses are harness extensions.
