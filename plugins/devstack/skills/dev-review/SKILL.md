---
name: dev-review
description: "Review a nontrivial diff for correctness, regressions, security and maintainability, preferably from an independent context."
---

# Review
Review the actual diff against the original acceptance contract and repository conventions. Look for concrete defects, edge cases, authorization bypass, privacy issues, concurrency, migration and rollback hazards; prioritize high-impact actionable findings with file and line references and reproduction. Inspect test quality, including negatives and whether tests were weakened. Distinguish observed failures from hypotheses. A clean review is not proof of correctness. If independent review is unavailable, label a same-agent review as such. Return blocking findings first, nonblocking issues second, then coverage and limitations. Do not approve or merge on the user's behalf.
