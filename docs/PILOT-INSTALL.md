# Install SMPStack for pilot v1

Pin the pilot workflow at `e6fed7985ac40d2fc168042698e110145c52a85c`. Use a fresh profile for a client smoke, or the explicit packet path for a measured Cloud trial. Changing the workflow bytes requires a new pilot configuration.

## Codex Cloud

For the measured mobile pilot, use the environment and task packets in [Mobile pilot](../evals/MOBILE.md). The treatment packet provides the exact pinned skills outside the candidate checkout. The baseline packet contains only the shared source and transport helper. This route uses the active Codex account and needs no nested CLI or added API credential.

For ordinary Cloud projects, start a Cloud task on a reviewed repository. From a trusted pinned checkout, preview and then apply the portable installation into that project's Git root.

```sh
python3 /path/to/pinned/smpstack/manage.py install /path/to/project
python3 /path/to/pinned/smpstack/manage.py install /path/to/project --apply
```

Review the installed files and merge the applicable `.devstack/AGENTS.fragment.md` into the project instructions. Commit the changes on an authorized branch. Start a fresh Cloud task on that project and verify `dev-mode` discovery. Use the portable coordinator if the native plugin or headless CLI is unavailable. Do this in a client smoke task outside the measured mobile arms.

## Local Mac Codex

Use Git, Python 3.9 or later, and an authenticated Codex installation for live model work. The ordinary portable commands require no separate API credential. In an isolated Codex profile used for this smoke, install the plugin from the pinned checkout.

```sh
git clone https://github.com/spencerpeyrot/smpstack.git
cd smpstack
git switch --detach e6fed7985ac40d2fc168042698e110145c52a85c
python3 -m unittest discover -s tests -v
codex plugin marketplace add "$PWD"
codex plugin add devstack@devstack-local
```

Open a fresh Codex session and invoke `$dev-mode` in a disposable project. Verify which copy is discovered. Disable duplicate project and global copies. The pinned plugin keeps the historical `devstack` install identifier. The Mac can prepare source fixtures, install the portable kit and run tests. The mobile pilot's final sandboxed oracle requires a Linux verifier. Mac GitHub regression jobs establish shell and Python portability; the actual Mac client discovery smoke still requires the target client.
