# External acceptance entry point
The ordinary local verifier is advisory. The external entry point makes the intended trust boundary explicit, but does not create that boundary by itself. Run a trusted, pinned copy of `acceptance.py` and `engine.py` from outside the candidate checkout, with a separately approved contract and oracle. The expected contract digest and full candidate commit must come from the trusted scheduler or reviewer, not candidate metadata. `acceptance.py` rejects mismatches, dirty candidates, unauthorized changes and missing/modified oracle inputs. It never merges, pushes or approves a release. High-risk acceptance is still subject to human approval. An oracle check may declare pinned `infra_exit_codes` for runner failures so those results are reported as blocked.

```
python3 /trusted/devstack/kit/acceptance.py --repo /candidate \
  --contract /trusted/task.json --oracle /trusted/oracle \
  --contract-digest APPROVED_SHA256 --revision CANDIDATE_FULL_GIT_SHA
```

Exit 0 means pinned checks passed with no high-risk approval requirement. Exit 1 means failed checks or unavailable evidence. Exit 2 means invalid inputs. Exit 3 means the pinned checks passed and the high-risk candidate still needs approval. The JSON contains the tested revision, oracle pin and evidence. A CI integration must not trust a result supplied by an agent or editable PR workflow.

## Deployment requirements
1. Keep gate implementation, approved contracts and oracle in a separately governed repository or protected workflow. Pin action dependencies to reviewed full SHAs. Set the required check/ruleset from trusted administration; a PR-controlled workflow alone is insufficient.
2. Checkout the exact reviewed candidate revision without persisted credentials. Fetch its baseline ancestry. Reject a mismatch with the scheduler's candidate SHA.
3. Run tests in an ephemeral least-privilege execution environment with no secrets, no writable gate/oracle, no network unless explicitly needed, process/resource limits and no access to the host or control plane. Python's verifier is not itself a sandbox; a same-user candidate could tamper with local files or processes. If these conditions cannot be met, label evidence advisory. For hostile code use a properly isolated execution service rather than the same process/host as the trusted verifier; keep scoring logic outside the candidate's execution boundary.
4. Bind the reported status to the tested revision and store results through the trusted CI identity. Require human review for high risk. Revalidate after any new commit.
5. Do not use privileged `pull_request_target` or `workflow_run` to execute untrusted code. See https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target and https://docs.github.com/en/actions/reference/security/secure-use .

The shipped `ci.example.yml` is an advisory local test template, not a required protected gate. We have not configured your GitHub ruleset, runner, secrets, or project-specific oracle. External acceptance tests are local synthetic tests only.

See [Independently governed acceptance](GOVERNED-CI.md) for the verifier owner, publisher and GitHub enforcement setup.
