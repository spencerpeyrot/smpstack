# SMPStack v0.5.0 — Cloud integration pilot
Independent Codex-first project, no third-party harness dependency. Prototype, not a replacement model runtime. The 18 existing skills are preserved; the main change is a deterministic serial workflow coordinator and externally pinned verification. Python 3.9+ and Git, POSIX/macOS/Linux. The portable kit requires no model calls of its own. The optional autonomous driver requires an installed authenticated Codex CLI and consumes model usage. No hosted SMPStack service.

## Quick start
- Read `docs/foundation/` for research/ADRs and target specification; read `docs/implementation-status.md` for actual implemented scope.
- `python3 manage.py install /path/to/project` previews a clean installation; add `--apply` after review. For v0.1 upgrades review Git diffs manually; installer refuses conflicts rather than silently replacing files. Merge `.devstack/AGENTS.fragment.md` into applicable AGENTS.md. Configure project checks only after review. The old `python3 .devstack/devstack.py verify` remains an advisory working-tree checker, not the new pinned oracle system.
- `python3 registry.py inventory` lists canonical skill content hashes. `python3 registry.py inspect /path/to/custom-skill` inventories without executing. `python3 registry.py stage /path/to/custom-skill --apply` copies to non-active quarantine. Audit all files (overlap, permissions, dependencies, secrets, licenses), then `python3 registry.py promote /path/to/staged-skill --reviewed-digest HASH --apply` explicitly adds a reviewed version. No scripts execute during import. Reinstall into a clean repo or review upgrades on a branch. The digest binds content but is not a security guarantee.
- `python3 -m unittest discover -s tests -v` runs software tests. `python3 kit/engine.py --help` shows commands. `kit/ENGINE.md` describes the exact durable workflow with a pinned external oracle and explicit recovery; example contract/graph are placeholders.
- Local native plugin metadata is in `plugins/devstack/plugin.json`; local marketplace is `.agents/plugins/marketplace.json`. Local marketplace installation and skill discovery were observed on the Codex Cloud CLI. Plugin-only mode provides skills; install the repository kit for deterministic commands. Avoid loading duplicate global/repository skills. Mobile cloud should use the reviewed committed repository version and provision dependencies, external oracle, and state path. No local plugin sync or cloud state persistence assumed. See https://developers.openai.com/plugins/build/plugins and https://learn.chatgpt.com/docs/environments/cloud-environments for client-specific setup; see the recorded Cloud integration and remaining release gates.

## Status
The engine validates task contracts and bounded declarative graphs, enforces serial node leases and attempt counts, stores atomic replayable checkpoints, requires clean candidate revisions and externally pinned oracle checks, and separates local evidence from approval. The portable engine uses manual implementation/review nodes. The optional autonomous CLI driver launches actual model sessions when installed and authorized; native app subagents, protected CI enforcement, independent review attestation, automatic memory promotion and empirical model improvement remain unverified or absent. Read limitations in `kit/ENGINE.md`. The next milestone is live local/cloud smoke testing, trusted CI and a matched baseline/treatment pilot, not adding speculative complexity.

## New in v0.3.0
`kit/parallel.py` provides manual worker-batch coordination inside a live serial write lease. Read `kit/PARALLEL.md`. The manual batch helper does not launch model sessions; do not treat worker commits as independent review or acceptance. The integration candidate is separate from the parent checkout. No auto-merge, push, or cleanup. Full release readiness and real client benchmarks remain pending.

## New in v0.4.0
`kit/autonomous.py` adds an explicitly authorized, bounded local `codex exec` loop with independent clones, optional disjoint parallel workers, structured separate-session review, pinned oracle execution, and bounded repairs. Read `kit/AUTONOMOUS.md` for the end-to-end procedure, limits and manual adoption. A missing CLI or invalid authorization blocks before any model execution. Do not auto-launch or nest it. Tests use a fake CLI to verify orchestration rather than model quality; real Codex CLI and cloud smoke tests are still required.

## Live smoke fixture
`python3 evals/prepare_smoke.py /absolute/new-smoke-directory` prepares a disposable installed project with a failing baseline and separately pinned oracle, and prints the exact opt-in live command. No model call during preparation. Run the command only after reviewing usage and authentication; see `evals/README.md` for the remaining local/cloud smoke and matched evaluation requirements.

## New in v0.5.0
- `kit/memory.py`: stage structured evidence-referenced lessons, approve exact digest after review, retrieve by project/tags, retire outdated lessons. No automatic instruction injection, no automatic proof of provenance. Store outside editable candidate; export only reviewed, non-sensitive information to Git for cloud portability.
- `kit/acceptance.py`: separate trusted entry point pins both contract and expected candidate revision, invokes the original oracle on committed files, returns a machine-readable result. Deployment in an isolated runner with an externally governed required check remains necessary; see `kit/ACCEPTANCE.md`. This is not a protected CI service or sandbox.
- `evals/benchmark.py`: opt-in paired pilot, plain baseline vs headless driver; randomized order, matched initial commit/contract/model, recorded wall time and call counts, no scoring if infrastructure blocked. Not a native plugin ablation or cost-equivalent benchmark. See `evals/README.md`.
- `python3 evals/prepare_smoke.py /absolute/new-directory --plain` creates a disposable plain baseline for the benchmark. Real model usage requires explicit authorization. No claim of live-client performance.

For the remaining authenticated-client, cloud, and comparative release gates, follow `docs/LIVE-VALIDATION.md`. Do not send secrets; only share redacted results and reviewed skills.


## Continue development

Start with the [committed handoff](docs/HANDOFF.md), [development progress](docs/DEVELOPMENT-PROGRESS.md), and [evidence registry](validation/README.md). The native Codex parent can use the portable engine without additional credentials. [Runtime routing](kit/CAPABILITIES.md) explains native worker delegation and opt-in headless execution. [Native benchmark provisioning](evals/NATIVE.md) covers isolated comparisons.

SMPStack is the product name. Existing identifiers including devstack, dev-mode, devstack-local, .devstack/, and DEVSTACK_CHILD remain compatible. [Brand migration](docs/BRANDING.md)
