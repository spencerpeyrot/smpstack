# Native Codex Cloud benchmark

The public suite calibrates fixtures and the evaluation process. Reserve private held-out variants under a verifier owner's control for any efficacy or policy-promotion decision.

## Prepare a trial

From a reviewed SMPStack checkout, run the generator with a model and reasoning effort that both Cloud sessions can select.

```sh
python3 evals/native_benchmark.py /absolute/new-pilot \
  --model YOUR_MODEL --effort YOUR_EFFORT --seconds 900 \
  --harness-revision "$(git rev-parse HEAD)" --seed 42
```

Each of the nine case directories has a one-commit source bundle, two prompts, a seeded arm order and a trial manifest. All acceptance files and the baseline verdict are under the separate verifier directory. The cases cover an existing ledger bug, multi-file catalog search, shipping-rule extraction, HTML-to-HTTP integration, tenant scoping, committed retry-policy recovery, disjoint import adapters, reporting ambiguity, and a routine copy edit.

1. Provision two distinct disposable Cloud tasks and checkouts per case in the specified order, both from the same verified source bundle. Keep the verifier directory, this authoring repository, prior model output and other trial results inaccessible inside either task. If using remote repos, import only the bundle baseline into a disposable repository. Confirm the initial tree is clean and the SHA matches the trial manifest.
2. Use separate task contexts with matched model, effort, permissions, operating system, dependency versions, user contact, and wall limit. Use a fresh profile for each arm. Disable SMPStack and overlapping harnesses in both profiles, then install the plugin from the pinned checkout into the treatment profile. Before timing, verify discovery of devstack:dev-mode at the installed path and compare its skill inventory digest to the pinned checkout. Reinstall if the cache has a different digest, even when its version label matches. Avoid other configuration differences. Paste the respective prepared prompt with a fresh context. Stop at the agreed elapsed cap and record time, tool calls, model usage where exposed, interventions and reviewers. Record whether a skill actually triggered. A reset exercise needs a new task opened from the committed handoff, with the same restart policy and budget for both arms.
3. Collect each final exact candidate commit. Transport it to the verifier without bringing hidden files into enabled agent contexts. From the trusted isolated runner, run the same checks for both candidates:

```sh
python3 /trusted/smpstack/kit/acceptance.py --repo /candidate-checkout \
  --contract /verifier/task.json --oracle /verifier/oracle \
  --contract-digest APPROVED_CONTRACT_DIGEST --revision CANDIDATE_FULL_SHA
```

Use container or VM resources that permit loopback for the HTTP fixture. Keep verifier ownership and any approval decision separate. Store the input pins and pass/fail/blocked result on the corresponding SHA. Map determinate paired acceptance into the fields in [Benchmark protocol](README.md), using the internally compatible arm label devstack for SMPStack when calling compare.py. Preserve partial and blocked observations without scoring them. Repeat trials with changed randomized order and use private held-out cases for effectiveness claims.

A nested CLI or a subagent sharing this author's workspace does not supply an isolated native trial. This workflow uses the ordinary authenticated Codex Cloud surface and does not require an extra API key.

For the three-case offline pilot with task packets, candidate bundle collection, and isolated Linux scoring, use [Mobile pilot v1](MOBILE.md). The general nine-case public calibration above remains useful for fixture development.
