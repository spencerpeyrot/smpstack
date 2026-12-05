# Validation record
- Linux container, Python 3.13 / Git: full regression run 108 passed, exit 0. This run was discovered before the final scoring regression was added; see `v0.5-automated-tests.txt`.
- Final targeted run: 23 passed, exit 0, including the additional oracle-vs-review scoring regression; see `v0.5-targeted-tests.txt`. Across the two runs 109 distinct test methods passed (86 existing + 23 new). The final full suite was not rerun as one invocation after adding the scoring test.
- Installed portable smoke: original synthetic baseline failed external acceptance; deterministic correction passed exact revision checks; installed memory command staged, approved and retrieved a lesson. See `v0.5-smoke-evidence.json`. The plain benchmark fixture was also successfully prepared. No model executed during either preparation.
- Fake CLI tests exercised real subprocess, candidate clones, review, bounded repair, oracle and paired trial orchestration. No real Codex executable or authenticated model available here; no live-client claim.
- Protected CI, native plugin, Mac and cloud compatibility, custom skills, measured quality/cost gains, and automatic policy evolution remain unvalidated or unimplemented as described in `docs/LIVE-VALIDATION.md`. Prior v0.4 evidence retained separately.

- The subsequent Cloud development pass reran all 109 imported tests in one invocation. It also recorded native portable execution, installed and repository skill discovery, a separate isolated calculator check, and a blocked matched headless pilot. [Cloud evidence](v0.5-cloud-evidence.json) · [Development progress](../docs/DEVELOPMENT-PROGRESS.md)

## Capability and acceptance development records

- Simulated subprocess tests exercise the authorization, review and paired-run control flow, including the first unauthorized response, later skipped calls, and redacted evidence.
- Deterministic integration covers clean bundle reconstruction, nine failing/known-good fixture pairs, exact-revision checks and the trusted publisher decision.
- Live agent evidence covers the portable Cloud work and separate-context source/skill review. The plugin discovery probe observes installation and discovery, while the Cloud skill's behavioral contribution remains unmeasured.
- Comparative native results are pending isolated sessions. Public fixture calibration is recorded separately from agent outcomes. [Capability evidence](v0.5-capability-evidence.json)

- Mobile pilot v1 freezes three representative cases and six arm packets. Six deterministic reference round trips passed through export, collection, and isolated grading. The behavioral report has zero comparable pairs until native Cloud tasks return candidate bundles and independent operator observations. [Pilot evidence](v0.5-mobile-pilot.json)
