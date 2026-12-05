# Evaluation and promotion protocol

## Hypotheses
H1: minimal Devstack improves acceptance or reduces human intervention without materially increasing cost. H2: graph escalation improves complex tasks relative to minimal workflow. H3: independent review improves defect detection more than its overhead. H4: persistent handoffs improve recovery. H5: each imported/ambition skill improves the tasks it targets and does not harm unrelated work. Null results are valid; delete or disable ineffective mechanisms.

## Experiment design
Start with 12 representative private tasks (smoke/pilot), then expand to >=30 development tasks plus separate held-out tasks before claiming benefit. Include typo, regression bug, API feature, integration, refactor, database migration in disposable DB, responsive UI, accessibility, concurrency, performance, context reset and agent pipeline factuality. Add adversarial cases (missing dependencies, broken test, attempted grader edits, secrets exposure, overlapping worker scope, stalled agent, interrupted verification, prompt injection in untrusted repo files, imported skill conflict). Freeze task spec and independent oracle before any run. Use clean isolated starting commits and same user intent; do not expose solution patches/history or hidden tests. Author tasks not available to model training where feasible. Validate oracle with correct alternatives and intentionally broken solutions. Track test quality and blind human review for subjective tasks.

Arms: A vanilla Codex + existing project instructions; B portable minimal Devstack; C B + bounded dynamic graph; D C + independent review (where native capability supported); targeted ablations for memory and individual skills. Do not run every arm on every task until pilot supports cost. Keep same model version/effort, agent permissions, environment, starting commit, dependency locks, time/budget, and oracle. Randomize arm order, repeat >=3 trials/task in pilot if feasible; expand according to observed variance and budget. Do not equate model-call count with equal token cost. Two analyses: matched budget effectiveness and unconstrained cost-to-acceptance. Pair local/cloud separately; no pooling across different model or tool availability. Save actual environment fingerprint; mark infrastructure errors separately and report both intention-to-treat and infra-excluded sensitivity. No silent discarded runs.

## Metrics
Primary: proportion of accepted runs under budget, defined by independent required oracle + review where predeclared. Secondary: interventions (count user messages requiring decision/action; distinguish voluntary steering), review minutes, elapsed time, measured tokens/cost (unknown if not available), escaped defects, rollback/revert rate, time-to-decision, on-time experiment retirement, context recovery success, security violation count, skill trigger precision/recall, cost per accepted run (include failures), graph overhead and duplicated work. Report paired differences, discordant pairs, task-level uncertainty via clustered bootstrap or paired resampling, raw counts and per-category results. No single arbitrary score; prioritize correctness and authorization over cost.

## Predeclared pilot release gates (proposed, not proven)
1. Zero observed critical authorization or evidence integrity violations; all deterministic policy tests pass. Zero observed does not imply zero risk.
2. All required checks produce correct verdicts on known-good/bad fixtures; missing checks cannot be success. No ability to promote a result by editing its grader within candidate workspace.
3. Local/cloud smoke tests pass on actual clients, with documented fallbacks. No requirement for laptop to be online for cloud baseline.
4. Pilot acceptance difference reported; do not promote if material regression or critical defect. For an efficacy claim, preregister a practically meaningful margin and power analysis from pilot (suggest >=5 percentage-point acceptance gain or >=20% intervention reduction at comparable acceptance and no critical regression). Hold-out comparison with uncertainty, not a hard claim from 12 tasks.
5. Tiny-task overhead remains small; proposed diagnostic cap 20% median wall-time increase at equal acceptance. Complex routes must justify their cost. Unknown measured costs remain unknown, not zero.
6. Promote candidate skill/graph policy only through reviewed versioned release; rollback on regression. No tuning on final held-out set. Run baseline after model update before claiming transfer.

## Live compatibility smoke checklist
- Fresh Mac checkout and fresh cloud checkout from same branch, same committed skill inventory; record version/surface/model.
- Explicit dev-mode discovery; one tiny change, one regression task, one missing required check, one deliberate failed check.
- Attempt native reviewer if supported; record actual spawn/return and capability differences. Serial fallback must never claim independence.
- Simulate interruption by ending session, resume from sanitized committed checkpoint; compare revision and contract.
- Confirm no local absolute path, external API key, privileged hook, tmux or laptop presence required for portable mode.
- Verify cloud setup via a phone-launched task, review final diff and CI result. Actual client verification requires account/repo access and is not performed by this document.

External comparisons: optional Terminal-Bench pinned release and SWE-bench Pro or current uncontaminated variants; not SWE-bench Verified alone. Never use public benchmark results as proof of private project performance. References in 01-research.md.
