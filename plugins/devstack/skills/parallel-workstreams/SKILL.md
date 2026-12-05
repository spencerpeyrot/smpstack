---
name: parallel-workstreams
description: "Decompose authorized engineering work into independent agent tasks with isolated workspaces, clear interfaces, integration checks and bounded concurrency."
---

# Parallel workstreams

1. Read repository conventions, git status and available orchestration tools. Respect existing user changes and current branch. Identify the critical path and shared contracts. Draw a dependency DAG; no child starts before required inputs exist.
2. Define work packages by outcome, allowed paths, interfaces, dependency IDs, acceptance commands, budget, and handoff artifacts. Assign exclusive write ownership for shared files, schemas, lockfiles and migrations; serialize overlaps or assign an integrator. Prefer independent vertical slices.
3. Use existing harness orchestration and separate branches/worktrees or sandbox equivalents when authorized. Do not reset, overwrite or clean a user's work. Start with limited concurrency; cap it by reviewer capacity, resource use and budget. If agent tools or isolation are unavailable, execute safely in sequence and disclose.
4. Have each worker return candidate revision, changed paths, tests and evidence, assumptions, unresolved risks and next dependencies. Treat worker reports as claims until verified. Coordinate API/schema changes before dependent work.
5. Integrate in dependency order on an authorized integration branch; review overlap and diffs and run cross-workstream checks after each risky merge and on final state. Stop new dispatch on repeated conflicts, failing gates or budget exhaustion. Keep unmerged work visible, not silently discarded.

## Output
DAG, work-package table, ownership map, candidate revisions, evidence and integration result. Leave merge to protected branches and release decisions subject to existing permissions. Use `references/work-package.md` for handoffs.

Source: essay pp. 7–9, 17–18. Git/worktree and ownership protocol are harness adaptations.
