# SMPStack brand migration

SMPStack is the external product name for documentation, the GitHub repository, and plugin descriptions. Devstack remains the internal compatibility namespace.

| Surface | Stable identifier |
| --- | --- |
| Plugin and local marketplace | devstack, devstack-local |
| Installed and repository skills | dev-mode, devstack:dev-mode, other existing skill names |
| Portable toolkit and advisory router | .devstack/, devstack.py |
| Headless recursion marker | DEVSTACK_CHILD |
| Existing project IDs, reports, contracts and development branch | Existing keys, paths and refs |

Existing projects can keep their identifiers and working installs. On upgrades compare managed files with the reviewed prior release, apply changes to a branch, preserve project customizations, rerun the project checks, and roll back with Git if needed. Historical evidence retains the original names. No global install or configuration rewrite is required.

A disposable project rehearsal installed the first published checkpoint, confirmed installer conflict preflight left the checkout clean, updated only reviewed managed files, and reverted to the exact prior Git tree. The project instructions remained intact. Existing projects should continue using the conflict preview and an explicit reviewed Git upgrade.
