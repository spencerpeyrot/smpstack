# Independently governed acceptance

The GitHub Actions matrix runs deterministic checks on the exact PR head or push SHA. It is advisory and executes candidate-controlled tests in an unprivileged job. Independent review, behavioral acceptance and merge enforcement require their own evidence.

## Provision a trusted verifier

1. Have a verifier owner outside the candidate team's write group create a private verifier repository or an equivalent protected runner. Pin reviewed versions of `acceptance.py` and `engine.py` there. Store acceptance contracts, expected digests, and hidden oracles there. Protect edits and require independent review of oracle or policy changes.
2. Resolve the PR head SHA using the provider, obtain that exact SHA on a runner with no write credentials, and recheck it immediately before evaluation. Use an isolated environment as described in [External acceptance](ACCEPTANCE.md). For untrusted code, put the candidate process in a sandbox or disposable VM without network, control-plane access or hidden expected results. Keep the scorer outside that boundary. The optional isolated calculator demonstrates this separation for one fixture.
3. Execute the trusted entry point with the trusted expected digest and exact SHA. Preserve its result and the oracle/version evidence in a trusted store. Separately record the reviewer's identity, reviewed SHA and final verdict. High-risk candidates remain pending until the designated reviewer approves that exact SHA.
4. In a distinct publisher job, give a dedicated GitHub App only the repository access and commit status permission it needs. Never provide that App token to the candidate runner or store it in the candidate repository. The publisher must derive the state from trusted outcome data, confirm the current PR head, and use a unique context such as `smpstack/independent-acceptance`. A GitHub Actions workflow editable by a candidate can create a similarly named check under the Actions identity.
5. Record a successful status on a disposable exact revision before requiring it. Under **Settings → Rules → Rulesets**, create an active ruleset targeting the default branch. Require pull requests, independent approval and dismissal of stale approvals, and add the status check with the dedicated App as its expected source. Restrict bypass and keep separate verifier/publisher ownership. Never bind enforcement to the shared GitHub Actions source. If the account cannot bind the expected source, retain the manual release gate.
6. Use disposable PRs to verify that a valid fresh status allows the expected revision and that missing, failed, stale, or same-name foreign-App statuses cannot satisfy the rule. Check what a user with bypass privilege can do. Save the ruleset evidence and the tested SHA before claiming enforcement.

The trusted publisher can use governed_gate.py to combine the acceptance report and provider-fetched review. Normalize the provider data to a JSON object with revision, reviewer (stable verified provider identity) and verdict (APPROVED or CHANGES_REQUESTED). Run from the trusted checkout with --contract, --contract-digest, --revision, --report, --review and at least one authorized --owner. A missing, stale or unauthorized review cannot produce a success payload. The script assumes the verifier supplies the contract, ownership list and provider review. Do not take any of these from the PR.

A publisher can post a trusted success with the following command in the verifier environment after all required evidence is validated. Provision the App installation token through the verifier's approved mechanism, set `GH_TOKEN` only for the publisher, and substitute trusted values for the variables.

```sh
gh api --method POST "repos/${TARGET_REPOSITORY}/statuses/${VERIFIED_SHA}" \
  -f state=success -f context=smpstack/independent-acceptance \
  -f target_url="$TRUSTED_RUN_URL" -f description='Pinned acceptance and review passed'
```

Record nonpassing outcomes as failure or pending as applicable. This checkout has no separate App identity or protected verifier deployment. The ordinary SMPStack workflow on Codex Cloud requires no additional API credentials.
