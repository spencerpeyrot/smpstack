# Devstack v0.5.0 development progress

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
