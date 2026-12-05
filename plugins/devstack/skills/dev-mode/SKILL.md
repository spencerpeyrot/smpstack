---
name: dev-mode
description: "Coordinate substantial coding work or an explicit dev-mode request. Skip ordinary questions and routine edits unless requested."
---

# SMPStack development mode

Read applicable AGENTS.md, inspect repository state, and preserve unrelated work. Treat the user's goal and permissions as the execution boundary.

Choose the shortest route. In an installed project, use python3 .devstack/devstack.py route --kind KIND --risk RISK. In plugin-only mode, use [the routing table](references/playbooks.md). Read only skills needed for the pending decision. A tiny low-risk edit needs a focused check.

For substantial work, establish the baseline, scope and required acceptance before edits. Consult [execution and evidence](references/execution.md) for durable runs, worker delegation, or external verification. Confirm capabilities and permissions before delegation. Use the portable sequence when the host cannot provide scoped workers.

Fix reproducible failures within the budget. Stop and diagnose repeated identical failures. Preserve independently governed acceptance. Commit a sanitized handoff when work spans sessions. Report the candidate, observed checks, review context, and unresolved blockers. Publishing, merging and deployment each require authorization.
