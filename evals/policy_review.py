#!/usr/bin/env python3
"""Quarantine evidence-backed skill proposals and validate a pinned held-out comparison."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "kit")]
import engine
import registry

MATCH = "task base_revision contract_digest oracle_digest model effort wall_seconds"


def propose(baseline, candidate, failure, quarantine):
    finding = engine.load(failure)
    engine.exact(finding, "task revision evidence_kind outcome observation")
    engine.require(engine.identifier(finding["task"]) and engine.revision(finding["revision"])
                   and finding["evidence_kind"] in {"live-agent", "comparative"}
                   and finding["outcome"] in {"FAIL", "BLOCKED"}
                   and engine.nonempty(finding["observation"]), "supply an observed failure")
    before = registry.inventory_skill(baseline)
    after = registry.inventory_skill(candidate)
    engine.require(before["name"] == after["name"] and before["digest"] != after["digest"],
                   "proposal must change the same skill")
    for entry in [*before["files"], *after["files"]]:
        engine.require(entry["path"].endswith(".md") and not entry["executable"],
                       "skill policy proposals are limited to Markdown")
    quarantine = quarantine.absolute()
    engine.require(quarantine.resolve() == quarantine
                   and quarantine != ROOT and ROOT not in quarantine.parents
                   and quarantine not in ROOT.parents,
                   "choose a non-active quarantine directory")
    staged = registry.stage(candidate, quarantine, True)
    engine.require(staged["digest"] == after["digest"], "candidate changed during staging")
    return {"state": "PENDING_EVALUATION", "skill": before["name"],
            "baseline_digest": before["digest"], "candidate_digest": after["digest"],
            "failure_digest": engine.digest(finding), "development_task": finding["task"]}


def pinned(path, expected):
    obj = engine.load(path)
    engine.require(engine.hexhash(expected) and engine.digest(obj) == expected, "artifact digest mismatch")
    return obj


def evaluate(proposal, plan, results):
    engine.exact(proposal, "state skill baseline_digest candidate_digest failure_digest development_task")
    engine.exact(plan, "proposal_digest tasks")
    engine.exact(results, "plan_digest trials")
    engine.require(proposal["state"] == "PENDING_EVALUATION"
                   and engine.identifier(proposal["skill"])
                   and engine.identifier(proposal["development_task"])
                   and all(engine.hexhash(proposal[key]) for key in
                           ("baseline_digest", "candidate_digest", "failure_digest"))
                   and proposal["baseline_digest"] != proposal["candidate_digest"],
                   "invalid proposal")
    engine.require(plan["proposal_digest"] == engine.digest(proposal)
                   and results["plan_digest"] == engine.digest(plan),
                   "proposal, plan and results must be bound")
    engine.require(isinstance(plan["tasks"], list) and len(plan["tasks"]) >= 2,
                   "predeclare at least two held-out tasks")
    tasks = {}
    for task in plan["tasks"]:
        engine.exact(task, MATCH)
        name = task["task"]
        engine.require(engine.identifier(name) and name != proposal["development_task"]
                       and name not in tasks and engine.revision(task["base_revision"])
                       and engine.hexhash(task["contract_digest"])
                       and engine.hexhash(task["oracle_digest"]) and engine.nonempty(task["model"])
                       and engine.nonempty(task["effort"]) and engine.integer(task["wall_seconds"],1,86400),
                       "invalid or repeated held-out task")
        tasks[name] = task
    outcomes = {}
    engine.require(isinstance(results["trials"], list), "trial results must be a list")
    for row in results["trials"]:
        engine.exact(row, MATCH + " arm skill_digest candidate_revision status evidence_digest")
        name = row["task"]
        arm = row["arm"]
        engine.require(engine.identifier(name) and arm in ("baseline", "candidate")
                       and name in tasks and (name, arm) not in outcomes
                       and all(row[key] == tasks[name][key] for key in MATCH.split())
                       and row["skill_digest"] == proposal[arm + "_digest"]
                       and engine.revision(row["candidate_revision"])
                       and engine.hexhash(row["evidence_digest"]), "trial differs from pinned plan")
        engine.require(row["status"] in ("PASS", "FAIL"), "blocked or unscored trial")
        outcomes[name, arm] = row["status"]
    engine.require(len(outcomes) == 2 * len(tasks), "complete held-out pairs required")
    wins = sum(outcomes[name, "baseline"] == "FAIL" and outcomes[name, "candidate"] == "PASS"
               for name in tasks)
    losses = sum(outcomes[name, "baseline"] == "PASS" and outcomes[name, "candidate"] == "FAIL"
                 for name in tasks)
    state = "READY_FOR_INDEPENDENT_REVIEW" if wins and not losses else "HOLD"
    return {"state": state, "pairs": len(tasks), "wins": wins, "losses": losses,
            "proposal_digest": engine.digest(proposal), "plan_digest": engine.digest(plan),
            "results_digest": engine.digest(results), "approval_required": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    stage = sub.add_parser("propose")
    for name in ("baseline", "candidate", "failure", "quarantine", "output"):
        stage.add_argument("--" + name, type=Path, required=True)
    review = sub.add_parser("evaluate")
    for name in ("proposal", "plan", "results"):
        review.add_argument("--" + name, type=Path, required=True)
        review.add_argument("--" + name + "-digest", required=True)
    digest = sub.add_parser("digest")
    digest.add_argument("artifact", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "propose":
            output = args.output.absolute()
            engine.require(output == output.resolve() and not output.exists()
                           and args.quarantine.resolve() in output.parents,
                           "use a new proposal file inside quarantine")
            value = propose(args.baseline, args.candidate, args.failure, args.quarantine)
            output.parent.mkdir(parents=True, exist_ok=True)
            with output.open("x",encoding="utf-8") as dst:
                json.dump(value,dst,indent=2)
                dst.write("\n")
        elif args.command == "evaluate":
            value = evaluate(*(pinned(getattr(args, key), getattr(args, key + "_digest"))
                               for key in ("proposal", "plan", "results")))
        else:
            value = {"digest": engine.digest(engine.load(args.artifact))}
        print(json.dumps(value, indent=2))
        return 0 if value.get("state") != "HOLD" else 1
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(json.dumps({"state": "BLOCKED", "reason": str(exc)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
