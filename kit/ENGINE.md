# Portable engine (experimental v0.2)
Use only for substantial tasks where durable state earns its overhead. A local-only advisory check is still fine for tiny changes. The native Codex parent agent executes manual steps. No native subagent, API call, parallel scheduler or automatic merge is implemented. Use `python3 .devstack/engine.py --help`.

## Before starting
- Work on a clean committed baseline, with permission to create a candidate commit on the current task branch. Never reset unrelated user changes. If committing is not authorized, report advisory tests rather than a revision-bound verdict.
- A human or trusted CI owner prepares an oracle directory outside the project: `checks.json` and any checker scripts/fixtures. Example `checks.json`: `{"checks":[{"id":"accept","argv":["{python}","{oracle}/accept.py"],"timeout_seconds":60}]}`. The oracle should test actual behavior independently, not merely assert that a file exists. Review all commands. The runner executes trusted configured argv (no implicit shell); candidate code may itself run arbitrary operations. Use an external sandbox with no secrets or privileged tokens. The runner is NOT a security sandbox.
- `python3 .devstack/engine.py oracle-digest /path/to/oracle` prints a hash of the files and executable flags. Pin it in the task contract before implementation. An external path alone is not an independent trust boundary; do not let the candidate agent create or edit the acceptance oracle after pinning it.
- Create contract and graph files outside the project, following `contract.example.json` and `graph.example.json`; replace placeholder hashes and scope. `python3 .devstack/engine.py plan /path/to/contract.json --kind refactor > /path/to/graph.json` generates a starter graph. The parent can propose a customized declarative DAG; validate it before running. Use narrow authorized write scopes excluding protected paths. The portable engine enforces serial execution and rejects unordered overlapping writes.
- `python3 .devstack/engine.py validate /path/to/contract.json /path/to/graph.json` validates the schema and bindings.

## Execute
For all stateful commands add `--state /absolute/path/outside/repo/run.json` and optionally `--repo /absolute/path/to/project`; below `E` means `python3 .devstack/engine.py`, and `S` means the `--state` argument pair. Run from the project root.

```
E init S /path/to/contract.json /path/to/graph.json
E status S
E start S build
# Execute the specific node using native Codex, within approved scope.
E complete S build --lease LEASE_FROM_START --summary 'Implemented and checked ...'
# Repeat for ready nodes. Before completing the last write node, commit the candidate if authorized.
E verify S verify --candidate FULL_COMMIT_SHA --oracle /path/to/oracle
```
Manual nodes record agent claims, not independently attested execution. Read-only nodes cannot change tracked or untracked (nonignored) worktree state; final candidate changes must fit contract scope. Per-worker scope is a planning constraint, not OS-level enforcement. Only the `verify` command can complete the verifier. Exact tracked blobs are materialized into a disposable directory per check; symlinks/submodules and >256 MiB trees are blocked, dependencies must be provisioned in the environment. No `.git` or original working tree is exposed by default; this is not isolation from filesystem/network access. Raw logs are omitted; output hash and byte count, exit code, elapsed time and cleanup request are recorded. For complex debugging collect sanitized detailed logs separately. The local `VERIFIED` verdict means the pinned required checks passed, not protected CI attestation, reviewer independence, or release approval. High-risk runs end `NEEDS_APPROVAL` even if checks pass. Optional check failures are distinguishable; infrastructure failures block the run. No native review is assumed.

## Failure and recovery
`E fail S build --lease LEASE --reason 'material new evidence and next approach'` records a failed attempt; if attempts remain the node becomes pending. `E recover S build --lease LEASE --reason 'inspected interrupted edits; worker stopped' --worker-stopped` is explicit recovery only: check the previous process has actually stopped and inspect edits first. Never blindly reclaim active work. `E skip S optional-node --reason 'not needed'` is permitted only for optional ready nodes. `E stop S --verdict BLOCKED --reason '...'` stops when no active lease exists. A terminal run is immutable through CLI; fixes after final verification failure require a new run and the original acceptance policy. Deadline blocks new starts; manual Codex activity cannot be forcibly stopped by this engine. Each checker has a timeout and process group cleanup request (escaped/detached descendants are not guaranteed killed). Interrupted verification leaves a persisted lease; recover explicitly. Checkpoint includes event hash chain to detect accidental corruption, not tamper-proof security. Clock rollback blocks replay. State snapshots exclude ignored files; do not rely on them for acceptance. Copy/export state only intentionally and sanitized; continuity across hosts requires identical committed repository/checkpoint and oracle contents. Do not commit raw state or sensitive summaries. No automatic synchronization.

## Cloud
Vendor the repository kit and skills, commit and push reviewed files yourself, configure Python/Git/project dependencies and provide a reviewed external oracle in the cloud environment. Store run state in an environment-specific path outside the repository; portable runs do not automatically survive cloud teardown. A fresh cloud task can consume a sanitized handoff and initialize a new run. Native plugin installation and Codex Cloud behavior remain untested. Protected CI and independent review are next milestones.

For independent write tasks see `PARALLEL.md` for the experimental v0.3 nested worker batch helper. The engine itself still has one serial lease.

For an explicitly authorized local Codex CLI execution loop, see `AUTONOMOUS.md`. That driver uses this engine's pinned verifier, not the portable DAG scheduler; its reports do not support automatic resume.

New checkpoints use schema 2 and capture executable-bit changes as well as bytes. Schema 1 checkpoints retain their original fingerprint for compatible replay. Initialize a fresh run at a clean committed boundary to use mode-aware snapshots for all future nodes.
