---
name: ambition-sprint
description: "Reframe a substantial project, feature, or roadmap at 2x, 5x, 10x, and 100x; select the highest valuable scope that can be verified."
---

# Ambition sprint

Use for substantial, open-ended work or explicit requests to challenge a plan. Do not expand a narrowly specified fix or change without authorization.

1. Read the goal, repo instructions, architecture, existing roadmap, baseline metrics and constraints. Distinguish observed facts from assumptions.
2. Describe four materially different options: 2x (delegate current work), 5x (parallel independent work), 10x (change roadmap using automated verification), 100x (change the question/product). These are hypotheses, not performance claims.
3. For each, state user outcome, incremental value, proof of success, dependencies, maintenance cost, reversibility, cost/time budget, and bottleneck. Include a no-change option if warranted.
4. Challenge inherited scope and model estimates. Apply `constraint-compression` to a promising option and `verification-first` to determine what can be proved. Select the highest valuable, checkable option, not the largest code diff.
5. Keep the original authorized scope intact unless the user approves a larger one. Where exploration is authorized, use a bounded sandbox spike to test an uncertain assumption. Never treat ambition as permission to deploy, spend, access secrets or bypass policy.

## Output
A ranked scope ladder, evidence-backed recommendation, explicit assumptions and a goal contract: outcome, non-goals, acceptance checks, budget, dependencies, rollback and approval boundaries. Identify which checks must exist before execution. If explicitly authorized to build, continue through the relevant execution and verification skills without stopping after planning.

Source: Osmani essay, pp. 3–8, 20–21. The goal contract is a harness adaptation.
