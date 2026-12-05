# Architecture and research decisions — 2026-12-05

Canonical skills under plugins/devstack/skills; native plugin manifest plus repo marketplace; manage.py vendors byte-identical skills and Python utilities into projects. The native plugin can use its Markdown playbooks without the repo kit. Runtime execution is Codex, not a new agent loop. The routing script operates on explicit classifications supplied by the agent, not an intent classifier. High risk escalates checks; research remains read-only; tiny tasks avoid planning. Native subagents are conditional; no fake independent reviewer. Persistent knowledge remains in approved repo docs and Git, not a shared database. CI is the trust boundary; the agent's own runner is advisory evidence, not tamperproof enforcement. No auto-merge, deployment, persistent background service or hooks yet. A plugin can be added later with richer hooks once their trust and environment model are verified. Use no additional API subscription for v0.1.

## Research and implications
- https://github.com/lgs/lauren-plugins/tree/main/pstack — single entry point and playbooks; independent implementation here, no third-party code copied.
- https://openai.com/index/harness-engineering/ — repo legibility, mechanical constraints, feedback loops.
- https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra — narrow triggers and progressive disclosure; avoid redundant prompting.
- https://arxiv.org/abs/2609.20804 — context, planning and tool effects vary by model/budget; evaluate components rather than maximize them. Preprint, not proof of our performance.
- https://arxiv.org/abs/2603.15401 — benchmark marginal utility of skills on real tasks; skill effects cannot be assumed.
- https://developers.openai.com/blog/eval-skills — evaluate both triggering and outcomes.
- https://developers.openai.com/plugins/build/plugins and https://learn.chatgpt.com/docs/environments/cloud-environments — documented plugin layout and cloud repo skill portability; validate real clients before claiming compatibility.
- Addy Osmani, Your Ambition is your Agent's Bottleneck, uploaded essay — original 11 skills retained as candidates, not presumed effective.

## Threats and limits
Repository instructions, skill imports, dependencies, tests and commands may be untrusted. Review before use. Runner executes trusted commands only by convention; it does not sandbox them. Git fingerprint excludes ignored files and untracked content; use a clean committed candidate and trusted external acceptance oracle for stronger evidence. A passing test can be irrelevant or compromised. CI policies, independent review, and permissions must be configured outside agent control. No claim of complete process-tree cleanup on timeout. No telemetry upload. Existing skill updates need reviewed diffs. Installer does not detect semantic conflicts or all global skill duplicates. No native plugin or mobile runtime smoke test in this environment.

## Next milestones, in order
1. Real local + mobile cloud smoke test; import custom skills; baseline matched tasks. Freeze v0.1.0.
2. Stronger revision-bound artifacts, CI gates, external acceptance fixtures; evaluate benefit before expanding orchestration.
3. Native subagent adapter, worktree ownership contracts, bounded repair loops and durable handoffs, only where supported. Add negative tests for permission boundaries.
4. Trace collection with redaction and opt-in; benchmark costs and intervention rates; ablate skills. Promote only validated updates; retain rollback version.
5. Optional hooks/MCP/SDK integrations only when measured bottlenecks warrant them. Hooks require explicit trust and provisioned scripts. Never depend on local-only features for cloud baseline.
