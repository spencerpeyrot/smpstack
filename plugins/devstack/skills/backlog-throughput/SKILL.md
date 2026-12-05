---
name: backlog-throughput
description: "Triage an agreed backlog by priority, risk and ease of verification; batch routine work and route uncertain or high-risk work to appropriate review."
---

# Backlog throughput

1. Read the approved backlog from available sources; do not invent items or assume stale items remain approved. Resolve duplicates and conflicting requirements. Record priority, outcome, dependencies and acceptance criteria; mark vague items as needing clarification or a discovery spike.
2. Assign risk and verification difficulty with evidence. Use the four lanes:
   - Low risk / easy: batch small independent changes with automated checks and bounded diffs.
   - Low risk / hard: small reversible pilot, observe signals, then keep or roll back.
   - High risk / easy: build with tests and independent evidence review; human approval for sensitive changes.
   - High risk / hard: reserve human judgment; spec or experiment first, not autonomous rollout.
3. Group approved easy work by ownership, dependency, user-facing coherence and release capacity. Limit work in progress to what can be reviewed and verified. Protect unrelated backlog items and user edits.
4. If execution is authorized, use `parallel-workstreams` and `verification-first`; report validated batches and blockers. Do not mark items done or update external trackers unless authorized. Use `release-decision` for exposure.

## Output
Ranked lane table (item ID, priority, risk, proof, dependency, disposition), batch plan, human decisions needed and verified throughput. Count independently accepted work, not generated PRs; track unshipped inventory separately.

Source: essay pp. 10–12, 17–18.
