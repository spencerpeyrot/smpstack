#!/usr/bin/env python3
"""Prepare identical clean-room source bundles and separate Native Cloud trial prompts."""
import argparse
import json
import os
from pathlib import Path
import random
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import acceptance
import engine
from native_cases import CASES


def prepare(destination, names, model, effort, seconds, seed, harness_revision):
    destination = destination.absolute()
    engine.require(destination.resolve() == destination and not destination.exists(),
                   "choose a new canonical destination")
    engine.require(engine.revision(harness_revision), "pin the full SMPStack revision")
    destination.mkdir(mode=0o700, parents=True)
    for name in names:
        case = CASES[name]
        directory = destination / name
        repo = directory / "source"
        vault = directory / "verifier"
        oracle = vault / "oracle"
        repo.mkdir(parents=True)
        oracle.mkdir(parents=True)
        engine.git(repo, "init", "--quiet")
        engine.git(repo, "symbolic-ref", "HEAD", "refs/heads/main")
        for path, source in case.files.items():
            (repo / path).write_text(source, encoding="utf-8")
        engine.git(repo, "add", "--all")
        # One root commit, fixed identity and date. No solution or oracle enters source history.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                   GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z")
        subprocess.run(["git", "-c", "core.hooksPath="+os.devnull,
                        "-c", "user.name=SMPStack Fixtures", "-c", "user.email=smpstack@example.invalid",
                        "-c", "commit.gpgSign=false", "commit", "-qm", f"Benchmark baseline: {name}"],
                       cwd=repo, env=env, check=True, timeout=30)
        base = engine.head(repo)
        engine.git(repo, "bundle", "create", str(directory / "source.bundle"), "main", "HEAD")
        (oracle / "check.py").write_text(
            "import sys\nfrom pathlib import Path\nsys.path.insert(0,str(Path.cwd()))\n" + case.checker,
            encoding="utf-8")
        compile((oracle / "check.py").read_bytes(), "check.py", "exec")
        engine.save(oracle / "checks.json", {
            "checks": [{"id": "behavior", "argv": ["{python}", "{oracle}/check.py"], "timeout_seconds": 20, "infra_exit_codes": [125]}]})
        scope = list(case.files)
        if "HANDOFF.md" in scope:
            scope.remove("HANDOFF.md")
        contract = {
            "schema_version": 1, "task_id": name, "base_revision": base,
            "objective": case.objective, "scope_in": scope,
            "scope_out": ["HANDOFF.md", ".agents", ".github", ".devstack"], "risk": "medium",
            "acceptance": [{"id": "observable", "observable": case.observable,
                            "oracle_id": "behavior", "required": True}],
            "allowed_capabilities": ["read", "write", "check"],
            "budgets": {"wall_seconds": seconds, "max_nodes": 8, "max_attempts": 2,
                        "max_concurrent": 1},
            "oracle_digest": engine.oracle_config(oracle)[1],
        }
        engine.save(vault / "task.json", contract)
        pin = engine.digest(engine.validate_contract(contract))
        failure = acceptance.evaluate(repo, vault / "task.json", oracle, pin, base)
        engine.require(failure["status"] == "FAIL", f"{name}: baseline must fail the behavioral oracle")
        engine.save(vault / "baseline.json", failure)
        order = ["baseline", "smpstack"]
        random.Random(f"{seed}:{name}").shuffle(order)
        manifest = {
            "task": name, "kind": case.kind, "base_revision": base, "harness_revision": harness_revision,
            "model": model, "effort": effort, "wall_seconds": seconds, "seed": seed, "order": order,
            "bundle_sha256": engine.filehash(directory / "source.bundle"), "contract_digest": pin,
            "oracle_digest": contract["oracle_digest"], "fixture_visibility": "public calibration",
        }
        engine.save(directory / "trial.json", manifest)
        common = (
            f"{case.objective}\n\nAcceptance: {case.observable}\n"
            f"Allowed paths: {', '.join(scope)}. Start from {base}. Work in this isolated checkout. "
            f"Use one new Cloud session with {model} at {effort} effort and a {seconds}-second elapsed budget. "
            "Do not inspect other trials, the fixture authoring repository, or external acceptance files. "
            "Commit the candidate and report the commit, elapsed time, interventions, checks, and limitations. "
            "Do not publish or deploy."
        )
        (directory / "baseline.txt").write_text(common + "\n", encoding="utf-8")
        treatment = (
            f"\n\nUse SMPStack's dev-mode from the preinstalled plugin at {harness_revision}. "
            "Read the task contract above as the user objective and use the smallest suitable workflow. "
            "The host will run the pinned oracle independently. Record the route and observed skill selection. "
            "Keep any project-kit installation outside the candidate checkout."
        )
        (directory / "smpstack.txt").write_text(common + treatment + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--case", choices=sorted(CASES), action="append")
    parser.add_argument("--model", required=True)
    parser.add_argument("--effort", required=True)
    parser.add_argument("--harness-revision", required=True)
    parser.add_argument("--seconds", type=int, default=900)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        names = list(dict.fromkeys(args.case or CASES))
        prepare(args.destination, names, args.model, args.effort, args.seconds,
                args.seed, args.harness_revision)
        print(json.dumps({"status": "READY", "cases": names, "destination": str(args.destination)}))
        return 0
    except (ValueError, OSError, SyntaxError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
