---
name: capability-ledger
description: "Record failed ambitious agent attempts in IMPOSSIBLE.md with reproducible checks and retry them when models, context or verification improve."
---

# Capability ledger

Use after a meaningful failed capability attempt or when explicitly asked to review/rerun the impossible list. Do not treat routine typos as model limitations.

1. Locate existing `IMPOSSIBLE.md` at repo root or follow repo conventions. Preserve existing entries. Record the task/outcome, sanitized prompt, relevant context/revision, model and harness version if known, tools/permissions, budget, attempted approach, exact failed or missing check, and evidence. Never store secrets, private customer data or full sensitive logs.
2. Classify cause: underspecified goal, missing/weak verification, missing context, tool/permission/environment limit, budget, integration conflict, probable capability limit, or unknown. Avoid claiming inherent impossibility from one attempt. Distinguish untested from tested failure.
3. Specify what would change the next attempt and its trigger (new model, better fixture, new tool, clarified goal). Write or improve a reproducible check when feasible. Record next eligible retry, not a promise of automatic execution.
4. For authorized retries, use equivalent original acceptance criteria and record changes to prompt/context/model. Isolate the attempt and preserve prior history. Record PASS/FAIL/BLOCKED/NOT RUN and actual evidence; if criteria changed, mark comparison non-equivalent. Close an entry only on demonstrated success, not self-assessment.

## Output
Update ledger if repo writes are authorized; otherwise present the proposed entry. Use `references/impossible-entry.md`. Summarize lessons and next retry candidates.

Source: essay pp. 19–21.
