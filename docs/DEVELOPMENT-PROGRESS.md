# SMPStack v0.5.0 development progress

## 2026-12-05 Cloud development pass

Development started from `b29a4c8895b08345c0ab4bdd6211cac98cb39d67`. All 109 imported tests passed together on Codex Cloud. The development branch uses Devstack's portable build, review and verify nodes with an external contract and run state. The verifier ran the full candidate regression suite. Scope and review were managed by the same Codex session.

- The installed autonomous driver initially failed clean-baseline validation before launching Codex. Its imports had created untracked files under `.devstack/__pycache__`. The installed kit now ignores its own cache. The installer preserves executable mode for reviewed skill assets and flags mode drift during preflight.
- Codex app-server discovered repository `dev-mode` in a portable install. A separate CLI profile installed the local marketplace plugin, discovered `devstack:dev-mode`, and listed all 18 packaged skills. The native Cloud agent used the portable coordinator to fix a disposable regression. The checkpoint was read back before review, only the authorized source file changed, and the pinned oracle accepted the exact commit. Plugin trigger efficacy and fresh-task resume remain open.
- The separately pinned Linux calculator checker kept expected results in the host verifier and ran the candidate with a read-only tree and an isolated network namespace. The known-bad baseline failed and the known-good candidate passed. Protected CI and independent review still require infrastructure and a verifier owner outside this development session.
- The external acceptance command now fails closed when the checkout changes during verification and returns an approval-required status for high-risk candidates even after a passing oracle. Explicit pinned infrastructure exit codes preserve blocked results. The benchmark records attempted calls and subprocess evidence on failure and leaves blocked acceptance outcomes null.
- The headless driver reached the installed Codex CLI after the fixture fix. A direct model request returned HTTP 401 despite a signed-in status. Both requested `gpt-5.4` pilot arms launched one CLI process, produced no candidate, and remained unscored. Token and cost evidence are unavailable.
- The memory ledger accepts a UTC recheck date and omits due lessons from retrieval. The proposed lesson in the validation directory is pending review. It does not modify active skills or acceptance policy.

The raw inputs and reports stayed in the Cloud scratch workspace. The durable record contains selected non-sensitive evidence and exact fixture revisions. [Cloud evidence](../validation/v0.5-cloud-evidence.json)

## Open release gates

- Authenticate the headless client and complete separate-session build and review, repeated matched trials, held-out tasks, and skill-trigger ablations. Record token usage, interventions and review time.
- Use the same reviewed package on an actual Mac client and in a phone-launched Cloud task. Execute the fresh-task handoff and reviewed memory export. Validate customer skills when supplied.
- Configure the required check from a separately governed repository or CI owner, with an isolated verifier and independent acceptance contracts. Verify that candidate changes cannot report a protected success. Review an upgrade and rollback against a previously installed release.
- Keep v0.5.0 in pilot status until these gates have evidence.


## 2026-12-05 capability and acceptance development

Starting checkpoint 4f50d81 was published on development/devstack-v0.5.0. Draft PR #1 records the engineering changes and evidence. A duplicate draft #2 was closed. An independent source review and a separate skill audit ran in native agent contexts with shared workspace access. The implementation used the portable coordinator because write isolation for native workers was unavailable.

- The capability adapter routes from observed tools, authorization and an enforceable scope. The headless driver interprets authenticated CLI failures as infrastructure blocks, stops siblings and later trials after a known rejection, and excludes ambient Git publishing credentials from child environment variables. No authenticated headless request was repeated after the prior Cloud rejection.
- Nine pinned native benchmark cases were generated. Each public baseline failed its behavioral oracle and each hand-written calibration revision passed. The baseline and treatment prompts share the task, checkout revision, oracle, model settings and wall budget. No independent pair ran in this development session.
- Verification uses a verified private oracle copy, deadline-bounds candidate tree reads, and detects executable-mode changes in new checkpoints. Legacy checkpoints and their worker batches retain their original fingerprint. The CLI clone omits unreachable Git objects. Reviewed skill staging copies privately and revalidates before publishing into quarantine.
- The PR workflow adds advisory Linux and macOS test jobs. An external gate validates exact candidate, oracle, required checks and separate approved review before producing the trusted publisher decision. GitHub reported no rules protecting main and denied this integration access to its Actions permission settings. An independently governed App and active rule remain pending.
- All 18 skills remain available. The entry skill loads execution notes on demand, and the plugin-only and installed-kit routing descriptions agree. The live discovery probe found devstack:dev-mode after a fresh marketplace install. A proposed entry change is in quarantine and pending held-out evaluation and separate approval.
- The committed handoff and brand migration preserve compatibility identifiers. [Evidence index](../validation/README.md) · [Handoff](HANDOFF.md) · [Draft PR](https://github.com/spencerpeyrot/smpstack/pull/1)

### Portability and handoff follow-up

A native worker with no previous task context followed the committed handoff at 8a281f3 and identified the remote branch, verifier responsibilities and remaining release gates without scratch files. It shared the development workspace and made no edits. A separate disposable-project upgrade from the first checkpoint preserved project-owned instructions, preserved all skill digests, and restored the exact prior Git tree after revert.

The first advisory CI run exposed a missing Python 3.9 build on Ubuntu 26.04 and nonpassing macOS jobs. Reproducing with a symlinked temporary ancestor exposed a real canonical-path issue in worker batches. Batch and quarantine paths now handle system directory aliases while screening final symlinks and checking boundaries on resolved paths. The matrix uses known Python 3.9 runner images and retains the current Linux and macOS jobs for Python 3.13. [Initial matrix](https://github.com/spencerpeyrot/smpstack/actions/runs/47542403518)

## 2026-12-05 mobile behavioral pilot

The pilot starts from e6fed79 and freezes that workflow for treatment. A separate review reproduced a legacy comparison defect that could count an explicitly failed trial as accepted despite mismatched reasoning effort and an exceeded time cap. Comparison now rejects those contradictions. The HTTP calibration declares inability to bind loopback as an infrastructure failure.

The routine copy, multi-file catalog, and tenant-authorization cases now have six offline Cloud packets, exact candidate bundle export, and verifier-only checks. The Linux grader keeps expected outputs outside candidate processes and records regressions separately from new behavior. The collector preserves missing observations, checks ownership of the candidate revision against the frozen plan, and excludes mismatched or unconfirmed pairs. The delegated GitHub integration returned HTTP 403 when asked to create a private pilot repository, so the primary route uses fresh standalone tasks with a single attachment each. Actual phone launches and comparative results are pending. [Mobile run instructions](../evals/MOBILE.md) · [Pilot install](PILOT-INSTALL.md) · [Readiness](READINESS.md)

Follow-up independent review identified risks in receipt relabeling, oversized numeric input, malformed archive handling, and comparisons across unequal outcomes. The collector now requires an operator-pinned task and archive digest, bounds compressed input, Git ingestion and checkout size, and keeps efficiency deltas for jointly passing pairs. The phone operator forwards the original files and task links; the verifier takes the digests.
