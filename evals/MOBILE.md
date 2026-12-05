# SMPStack mobile pilot v1

The treatment is frozen to commit `e6fed7985ac40d2fc168042698e110145c52a85c`. It uses the pinned SMPStack Markdown workflow explicitly. The pilot measures this workflow on native Cloud sessions. Plugin discovery and automatic triggering are separate client checks.

| Case | Task | Behavioral check | Regression check |
| --- | --- | --- | --- |
| help-copy | Routine copy correction | Exact corrected help text | Original usage line stays intact |
| catalog-filter | Multi-file feature | Inclusive price filter through the catalog service and HTTP adapter | Existing callers, search, and order still work |
| tenant-isolation | Authorization correctness | Only the authenticated tenant's active projects are visible | Missing identity and inactive rows stay excluded |

The public descriptions and source fixtures are suitable for a calibration pilot. The generator freezes fresh verifier-only inputs. Private held-out tasks are still needed for general efficacy and policy promotion.

## Configure once

In Codex Cloud settings, create or select a fresh Default environment named **SMPStack Pilot Offline** for this pilot. Leave the repository unset, disable agent internet, and make Git and Python 3 available. Disable connectors, tools that can retrieve external repositories or other tasks, custom global workflow instructions, and cross-task memory where offered. Use fresh workspaces with no shared directories, verifier files or completed trial results. Check these controls before starting. If mobile cannot launch a standalone Cloud task with an attachment, or the account cannot enforce this environment, pause the pilot. GitHub rejected delegated private-repository creation with HTTP 403. The supported fallback is for the owner to create six empty private case repositories, with each task scoped to only its own repository, and seed them from the corresponding source bundles. Keep runtime internet and broad connectors disabled even with that fallback.

## Six launches from your phone

1. Download and extract the pilot index archive on your phone. Follow the numbered order in its index. For each row, start a **new Cloud task** with **SMPStack Pilot Offline**, the printed model and reasoning effort, and no repository. Attach only that row's ZIP and paste its prompt. Leave the other ZIPs and every verifier file outside the task.
2. Let the task run without coaching. Apply the same wall cap to every arm. At completion, save its result ZIP and task URL or unique task ID. If the UI reports elapsed time, record it. Otherwise use your measured time from sending the prompt to the final response. Stop an over-budget task and mark it as such. The task-side timer is a cross-check because it starts after bootstrap. If the CLI or UI cannot select or confirm the pinned model or effort, record an ineligible trial and do not silently substitute a profile.
3. In **one message to the original verifier conversation**, attach the six result ZIPs and provide the observations below. If an archive is missing, identify the corresponding packet. The implementation tasks need no GitHub push or token. Use the original verifier workspace for scoring and keep its result away from any remaining implementation sessions.

For each row give `packet | task ID/link | elapsed seconds | interventions | input/output tokens | workflow/unnecessary actions`. Confirm once that all six used the pinned model and effort, offline environment, permissions, and fresh isolated task configuration. List any deviations by packet. Confirm that the baseline ran without the workflow and the treatment followed the pinned skill; ask the verifier to read the final task notes or supply the relevant excerpts. Supply available UI telemetry only. One initial prompt is not an intervention. Count human follow-ups needed to complete the work. Count observable workflow-only actions such as routing, standalone planning, checkpointing and skill reads. An action is unnecessary only when it contributes no implementation, verification, or required handoff evidence. Record unknowns instead of guessing. Report outcome checks even when secondary metrics are unavailable.

## Verifier commands

On a trusted Linux verifier with Git, Python, bubblewrap, and prlimit, prepare outside the source tree. Keep the verifier directory with a custodian who never supplies it to an implementation task.

```sh
python3 evals/mobile_pilot.py prepare /absolute/new-pilot \
  --revision e6fed7985ac40d2fc168042698e110145c52a85c \
  --model gpt-5.4 --effort medium --seconds 900 --seed 42
```

Change model or effort only before launching the pilot, and regenerate the whole plan for that configuration. The three case pins, frozen per-pilot oracles and randomized pair order are committed to the private plan digest. Each packet contains a single-root source bundle, its own instructions, and treatment-only skill files where applicable. It contains no other arm's output or private grader data. The arm helper bootstraps the source and returns an exact-SHA candidate Git bundle. A task-side receipt is transport evidence. Verify eligibility from the operator's independent observations.

Associate each unmodified download with its verified task ID from the operator's original mobile submission, before accepting the candidate. The trusted collector calculates its SHA-256 and records it as archive_sha256 in the observation template. Use the provider task link or the operator's direct download/forwarding record to establish this mapping. The candidate receipt cannot attest its own arm assignment. Place the pinned ZIPs in the incoming directory under their packet names. The phone operator does not calculate hashes. Run from the trusted version of SMPStack:

```sh
python3 evals/mobile_pilot.py score --vault /absolute/new-pilot/verifier \
  --incoming /absolute/incoming --observations /absolute/observations.json \
  --plan-digest FROZEN_PLAN_DIGEST --output /absolute/results
```

The scorer derives the verdict from pinned independent checks, checks candidate ancestry and scope, separates regressions, and marks missing, over-budget or unmatched arms ineligible for comparison. Candidate modules run in a network-isolated subprocess with a read-only source mount. Expected outputs stay with the scoring process. The default engine's public calibration checker remains advisory for candidate code loaded in its own interpreter. If bubblewrap provisioning fails, stop and use a suitable verifier instead of relaxing isolation. Run the same verifier for both arms. The JSON report retains candidate SHAs, evidence digests, and available raw metrics and jointly passing paired efficiency deltas; the Markdown report is suitable for reading on a phone.
