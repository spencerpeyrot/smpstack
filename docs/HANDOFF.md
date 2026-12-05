# Resume SMPStack development from Git

Use branch development/devstack-v0.5.0 and its current reviewed commit. The first published integration checkpoint is 4f50d81959aef395ce8fa07c710d1305afdaf394. Draft PR #1 tracks the subsequent development. Verify the checkout before starting.

```sh
git fetch origin development/devstack-v0.5.0
git status --short --branch
git rev-parse HEAD origin/development/devstack-v0.5.0
git log -4 --oneline
python3 kit/capabilities.py route
python3 -m unittest discover -s tests -v
```

Read [AGENTS.md](../AGENTS.md), [development progress](DEVELOPMENT-PROGRESS.md), and [the evidence index](../validation/README.md). Use [live validation](LIVE-VALIDATION.md) for remaining release gates. The native parent can implement serially using the portable kit. The managed nested CLI previously returned HTTP 401; avoid retrying model calls until that profile has a usable sign-in. Read-only independent review is available in some Cloud task surfaces and can share a workspace.

If old scratch state is unavailable, create a new external checkpoint from the current clean Git commit. Restore the exact objective, allowed paths and acceptance from committed task documentation or a contract supplied by its verified owner. Do not recreate a live lease or infer passing checks. Obtain a separately reviewed oracle and pin it before initializing a new run. Without that oracle, report advisory tests and continue authorized work. Recover a live lease only after confirming the previous worker has stopped.

When handing off again, update this pointer and the progress record with the candidate SHA, base SHA, pending work, evidence links, capability blockers, and next command. Keep committed artifacts sanitized. Do not commit credentials, session histories, or raw live state. Use Git history to retain superseded evidence and state transitions. The default workflow uses no workspace API key.
