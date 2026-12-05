# Opt-in autonomous local driver (v0.4)

Use for a substantial, bounded implementation task on a trusted repository with a separately reviewed acceptance oracle. The portable engine remains the default for ordinary in-session work and cloud environments without a usable nested Codex CLI. The driver calls the actual installed `codex exec` executable; no hosted Devstack service or extra framework is needed. Model calls consume the account/API allowance used by that executable. Do not launch automatically or recursively.

## Setup and run

1. Install the repository kit (`manage.py install PROJECT --apply` from the distribution) and review the AGENTS fragment. Ensure the Codex CLI is installed and authenticated in a dedicated, low-privilege environment. Check `codex exec --help` for `--sandbox`, `--json`, `--output-schema`, `--output-last-message`, and optional `--model`. This adapter targets those flags; exact runtime compatibility is not yet verified against a live CLI. Prefer a trusted, secret-free repository. Do not weaken sandbox or approval settings to make a run pass.
2. Make a clean, committed baseline in the source repository. Have a reviewer prepare the separate oracle folder following `ENGINE.md`. The oracle must include `checks.json` with executable checks that test the promised behavior, not just the existence of files. Pin its content digest via `python3 .devstack/engine.py oracle-digest /absolute/oracle`. Fill a copy of `contract.example.json` with the full baseline revision (`git rev-parse HEAD`), actual objective, narrow allowed/excluded paths, observable acceptance criteria, required check IDs, and budgets. Review it before authorizing model calls. Use an external contract path.
3. From the source checkout, run with a new absolute directory outside both repository and oracle:

```bash
python3 .devstack/autonomous.py \
  --repo "$PWD" \
  --contract /absolute/task.json \
  --oracle /absolute/oracle \
  --run /absolute/new-run-directory \
  --max-calls 6 --call-timeout 300 --authorize
```

`--authorize` explicitly permits model calls, scoped edits and commits in disposable candidates, not source-branch changes, network side effects or release. Optional `--model` selects a model supported by the installed CLI; optional `--codex` selects a trusted executable. The wall-clock budget, per-call timeout, call cap, and contract attempt cap bound the loop. `max_nodes` and `max_concurrent` describe the separate portable DAG engine, not this local driver's execution schedule. Neither driver meters token cost. Run serially by default. If truly independent work exists, pass `--workers /absolute/workers.json` with the format in `PARALLEL.md`; two to four disjoint scopes run in separate clones, then their net patches are integrated. Subsequent repair is serial. Any unsupported environment should fall back to the portable engine, not bypass permissions.

## Results and adoption

The source checkout is never intentionally edited. The candidate clone has its origin removed. The driver commits the scoped changes, launches a fresh read-only review session, validates its structured response, runs the pinned oracle against the exact candidate, and records outcomes in `report.json`. It repairs review or oracle failures up to the attempt and call budgets, stopping on repeated failure signatures, timeout, infrastructure failure, malformed review, dirty review, or scope violations. `VERIFIED` means local oracle pass plus a separate session's PASS review. High-risk work yields `NEEDS_APPROVAL`; `FAILED` and `BLOCKED` are not success. Review JSON files may contain sensitive text; keep the run folder private. The report hashes the review findings instead of including their raw content. The report is atomic but is not an authenticated audit ledger or resumable workflow. If interrupted, preserve and inspect the run directory; create a new reviewed run if appropriate.

Inspect `git -C /absolute/new-run-directory/candidate diff BASE CANDIDATE` and the report. The source stays unchanged; no push, merge or adoption is automatic. If authorized and the source is still at the clean original baseline, fetch the specific candidate from the local clone and review before fast-forwarding a task branch. For example, `git fetch /absolute/new-run-directory/candidate FULL_SHA` then `git merge --ff-only FETCH_HEAD`. Never do this to unrelated work or the main branch without explicit approval. Run the repository's protected CI independently before release.

## Trust limits

Clones and net-diff checks are not OS security boundaries. The CLI receives the invoking user's authentication and config; its read-only and workspace-write permissions must actually be enforced by the runtime. Untrusted repository/config/hooks or checker code may attempt side effects. Use real isolation and minimal credentials, and do not expose sensitive repositories to a model without approval. Review is separate in session context, not statistically independent or protected attestation. The driver has no automatic cloud resume, native app subagent integration, or measured improvement over normal Codex. Test-double coverage demonstrates software behavior, not real model success. Live smoke and controlled baseline comparisons are required before treating the driver as production-ready.
