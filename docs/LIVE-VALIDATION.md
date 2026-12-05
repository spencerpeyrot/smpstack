# Live validation handoff
The current package is an experimental release. The synthetic tests cannot establish behavior of an authenticated Codex installation, plugin support in a particular client, cloud parity or measured development improvement. Use a disposable directory and non-sensitive repository. Do not share credentials or API keys.

## Mac smoke
1. Unzip the release. From the extracted directory run `python3 -m unittest discover -s tests -v` and `codex --version`. Record the platform, CLI version, selected model, reasoning level, and configuration (without secrets).
2. Disable overlapping global skills/harnesses for this test, and use a dedicated authenticated Codex environment. Run `python3 evals/prepare_smoke.py "$HOME/devstack-live-smoke"` (destination must not exist). Review the printed `live_command` and the external contract/oracle. The command consumes model usage; execute only when approved.
3. Inspect `run/report.json`, candidate Git diff and review responses. The source must remain at the initial revision; the candidate must pass the pinned oracle and review. Do not automatically adopt changes. Report blocked runs faithfully.
4. Separately test actual plugin installation using the currently documented Codex plugin/marketplace mechanism, then invoke `$dev-mode` in a disposable project; verify actual skill selection. The manifest's static validation does not prove installation.

## Mobile Codex Cloud smoke
1. Provision a disposable GitHub repository containing the installed portable project (the baseline), and a cloud environment with Python/Git and necessary dependencies. Use the repository skills and merged AGENTS.md. Do not include hidden oracle inputs in the editable repository. Provision the trusted oracle and task contract independently via approved infrastructure, if available.
2. From the phone select that repository/environment and request the same calculator fix using dev-mode. Use the portable engine; do not assume nested headless CLI sessions or native subagent access. Capture which capabilities are actually available, exact commit, evidence and remaining blockers. If a trusted oracle is not available in-cloud, export the candidate commit for external verification; do not label advisory checks as protected acceptance.
3. Test a fresh cloud task and session handoff using committed project documentation and a reviewed non-sensitive memory export. No claim of cross-device session or memory sync until tested.

## Benchmark and final gate
Use `evals/prepare_smoke.py --plain` and `evals/benchmark.py` as documented. Collect actual model usage/cost and compare accepted outcomes, calls, latency and review burden. Expand to held-out bug/feature/refactor/performance cases with repeat trials. Test plugin skills separately against the same native session, then ablate one component at a time. Do not conclude superiority from the single calculator fixture. Configure an externally governed required check and isolated runner as in `kit/ACCEPTANCE.md`. Integrate the user's existing reviewed skills without overwrites. A final release must record each live test, actual environment and result, benchmark limitations, and the independent CI configuration; unresolved items stay open.

## Recorded Cloud run

The Cloud development pass verified repository and installed plugin discovery on the Codex CLI and executed the portable workflow using the native Cloud agent. Nested CLI turns failed authentication. The run leaves Mac, phone launch, fresh-task handoff, matched behavioral efficacy and protected required-check configuration open. [Development progress](DEVELOPMENT-PROGRESS.md)

## Next isolated sessions

Use the [native benchmark provisioning guide](../evals/NATIVE.md) for separate Cloud tasks. A missing headless sign-in or rejected turn is an infrastructure blocker. Continue the default workflow in the native parent. Use the [governed CI guide](../kit/GOVERNED-CI.md) to provision a dedicated status publisher and verify enforcement independently.
