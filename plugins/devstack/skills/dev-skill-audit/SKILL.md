---
name: dev-skill-audit
description: "Import, deduplicate or revise existing agent skills, or investigate why a skill fails to activate or improve results."
---

# Skill audit
Inspect the complete skill directory and required scripts, dependencies, permissions, secrets exposure and applicable licenses. Identify overlapping triggers, conflicting instructions, assumptions about OS or agent APIs, and excessive context. Preserve original skills until replacement is approved. Prefer narrow descriptions and progressive disclosure. For each candidate record use cases, non-use cases, test scenarios, and local/cloud dependencies. Do not run unknown scripts. Import only reviewed content via the canonical repo tool; evaluate with and without the skill, including negative activation cases. Keep changes only when evidence supports them.
