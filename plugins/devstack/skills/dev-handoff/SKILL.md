---
name: dev-handoff
description: "Preserve task state before context reset, transfer to another agent, or resume a complex interrupted change."
---

# Handoff
Record goal, non-goals, current branch and base revision, relevant paths, decisions with rationale, acceptance checks and their exact status, current blockers, next concrete actions, and owner. Separate facts from hypotheses. Store only in a project-approved location; never persist secrets or raw sensitive logs. On resume verify branch, working tree and evidence freshness; do not trust stale claims. Update the current checkpoint pointer and retain prior evidence in Git. Record the exact candidate revision, pins, and any unresolved lease. When scratch state is gone, initialize a fresh run from committed context and preserve prior verdicts. Never promote a transient hypothesis to durable project policy.
