# Capability and compatibility matrix

Observed public feature emphasis, not comparative score or exhaustive product support.

| System | Useful pattern | Risk if copied uncritically | Devstack decision |
|---|---|---|---|
| Claude Code / Anthropic | long-horizon, independent agents, verification | cost, redundant loops, private internals inaccessible | compose checkpoints and evaluation; native adapter optional |
| Codex | native tools, skills, cloud tasks | surface differences | first-class backend, portable baseline |
| pstack | unified router, selective playbooks | overly rigid role panels | one entry point; dynamically choose primitives |
| Pi | minimal agent loop, extensions | recreating runtime | borrow minimalism only |
| Aider | context-aware repo maps | stale index or duplication | map on demand |
| OpenHands | event and workspace interfaces | server complexity | local JSON events first |
| SWE-agent | task-specific tool interfaces | brittle custom commands | concise verification output |
| OpenCode | permission-aware agent profiles | role may not imply enforcement on other host | trust runtime boundaries |
| OMC/OMX | team coordination and continuation | stacked loops, tmux portability | one controller, optional backend adapter |
| Osmani essay | scope ambition and learning | uncontrolled scope and cost | explicit strategic mode and kill criteria |

## Target environment matrix
D = documented capability on relevant surface (check client/version); B = portable baseline design, not tested; ? = requires smoke test; N = not relied upon. Mobile cloud is hosted execution, not a remote connection to a Mac.

| Feature | Mac CLI/desktop | Mobile-launched cloud | Fallback |
|---|---|---|---|
| Repo AGENTS.md, .agents/skills | D | D | use committed files and explicit dev-mode |
| Personal local skills | D | N (no automatic sync) | vendor reviewed skills |
| Git / Python runner / project dependencies | B | B, provision | report BLOCKED if absent |
| Native plugin marketplace | D | ? | repo distribution |
| Hooks | D, trust required | ?, limitations differ by mode | explicit gate and external CI |
| Native subagents | D | ? | serial execution, disclose reviewer not independent |
| Isolated worktrees | B | ? filesystem/tool permissions | serial or disjoint read-only work |
| Native Goal mode / continuation | ? | ? | checkpoint, bounded manual continuation; no hook loop stacking |
| Nested Codex CLI/SDK authenticated | ? | N | native parent agent implements nodes |
| Shared remote MCP | D where configured | ? | local repository artifacts; no dependency |
| Durable checkpoint after task ends | B if committed/exported | B if committed/exported | never assume ephemeral disk survives |
| CI external to agent | B if configured | B if configured | report checks only, not merge-ready |

Sources: [cloud](https://learn.chatgpt.com/docs/environments/cloud-environments), [skills](https://learn.chatgpt.com/docs/build-skills), [hooks](https://learn.chatgpt.com/docs/hooks), [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents), [plugins](https://learn.chatgpt.com/docs/plugins), [modes](https://learn.chatgpt.com/docs/environments/modes).

Important: custom subagent profiles do not establish independent security sandboxes; inherited permissions apply. A claimed adapter feature must be observed in a smoke test, and a local-only feature must never become a cloud prerequisite.
