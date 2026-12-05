#!/usr/bin/env python3
"""Generate offline mobile task packets and score returned bundles on a trusted Linux verifier."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"kit"))
import acceptance
import engine
import native_benchmark

CASES=("help-copy","catalog-filter","tenant-isolation")
ENVIRONMENT="SMPStack Pilot Offline"
PERMISSIONS="offline-local-files-no-delegation"
METRICS=("human_interventions","input_tokens","output_tokens","workflow_actions","unnecessary_actions")


def vectors(task):
    tag=secrets.token_hex(6)
    if task=="help-copy":
        return ({"file":["help.txt","Synchronize records\n\nUsage: sync --dry-run\n"]},
                {"suffix":["help.txt","\n\nUsage: sync --dry-run\n"]})
    if task=="catalog-filter":
        exact=151+secrets.randbelow(100)
        rows=[{"name":tag+" Bar","price":0},{"name":tag+" Bread","price":exact},
              {"name":"Tea "+tag,"price":exact+1},{"name":"Tea","price":17}]
        added=[
            ["search",[rows,tag.upper(),0],rows[:1]],
            ["route",[rows,{"q":tag.upper(),"max_price":str(exact)}],[200,rows[:2]]],
            ["route",[rows,{"max_price":"0"}],[200,rows[:1]]],
        ]
        added.extend(["route",[rows,{"max_price":bad}],[400,[]]] for bad in ("","-1","3.5","no"))
        return {"cases":added},{"cases":[["search",[rows,tag.upper()],rows[:3]],
                                        ["route",[rows,{"q":tag.upper()}],[200,rows[:3]]],
                                        ["search",[rows,"missing"],[]]]}
    rows=[{"tenant":tag,"id":11},{"tenant":tag+"other","id":12},
          {"tenant":tag,"id":13,"active":False},{"id":14}]
    return ({"cases":[["tenant",[rows,tag],rows[:1]],["tenant",[rows,tag+"other"],rows[1:2]],
                      ["tenant",[rows,"unknown"],[]]]},
            {"cases":[["tenant",[rows,None],[]],["tenant",[[rows[2]],tag],[]]]})


def freeze_oracle(task, folder, calibration):
    oracle=folder/"oracle"
    oracle.mkdir()
    shutil.copyfile(Path(__file__).with_name("mobile_oracle.py"),oracle/"runner.py")
    behavior,regression=vectors(task)
    checks=[]
    for name,data in (("behavior",behavior),("regression",regression)):
        engine.save(oracle/f"{name}.json",data)
        checks.append({"id":name,"argv":["{python}","{oracle}/runner.py",f"{{oracle}}/{name}.json"],
                       "timeout_seconds":30,"infra_exit_codes":[125]})
    engine.save(oracle/"checks.json",{"checks":checks})
    contract=engine.load(calibration/"verifier/task.json")
    contract["oracle_digest"]=engine.oracle_config(oracle)[1]
    contract["acceptance"].append({"id":"preserve","observable":"Preserve the existing supported behavior",
                                  "oracle_id":"regression","required":True})
    engine.save(folder/"task.json",contract)
    pin=engine.digest(contract)
    result=acceptance.evaluate(calibration/"source",folder/"task.json",oracle,pin,contract["base_revision"])
    engine.require({r["id"]:r["status"] for r in result["evidence"]["checks"]}
                   =={"behavior":"FAIL","regression":"PASS"},f"{task}: baseline calibration unavailable")
    engine.save(folder/"baseline.json",result)
    return contract,pin


def skills(revision,repo):
    files={}
    prefix="plugins/devstack/skills/"
    names=engine.git(repo,"ls-tree","-r","--name-only",revision,"--",prefix).decode().splitlines()
    for name in names:
        relative=name[len(prefix):]
        engine.require(engine.safe_path(relative) and relative.endswith(".md"),"pilot skills must be Markdown")
        files[relative]=engine.git(repo,"show",f"{revision}:{name}")
    engine.require("dev-mode/SKILL.md" in files,"pinned dev-mode missing")
    return files


def prompt(packet, contract):
    tag=packet["packet_id"]
    scope=", ".join(contract["scope_in"])
    mode=("Before editing, read the supplied skills/dev-mode/SKILL.md in the run directory and follow it. "
          "This is the explicit portable SMPStack treatment. Load only relevant supplied skill files."
          if packet["arm"]=="smpstack" else
          "Use ordinary Codex in this task. The environment must have no SMPStack or overlapping custom workflow instructions.")
    return f"""# {tag}

> Start a fresh Codex Cloud task. Select no GitHub repository and choose {packet['environment']}.
> Configure {packet['model']} with {packet['effort']} effort before sending.
> Use the same offline permissions on all six tasks. Attach only {tag}.zip.

Implement this task using only the attached packet. Extract it, then start with
`python3 mobile_arm.py start /tmp/{tag}` from the extracted directory.
The command checks out the only authorized source repository, the attached bundle at
`{packet['base_revision']}`, under `/tmp/{tag}/checkout`.
Use the candidate branch. If the packet, source revision, or session setup differs, stop and report the mismatch.

{contract['objective']}

Acceptance: {contract['acceptance'][0]['observable']}.
Allowed edits: {scope}. {mode}

Finish within {packet['wall_seconds']} seconds. No external tools, network, delegation,
user follow-up requests, or workspace sharing. Run focused local checks as needed.
Commit the final edits in the candidate branch. Return to the extracted packet directory
and run `python3 mobile_arm.py finish /tmp/{tag}`. Attach or link the resulting
`{tag}-result.zip` in your final response. Include the full candidate SHA, the checks
you ran, and any workflow-only actions (skill reads, planning, routing, checkpoints,
or agent coordination). Do not push, deploy, or claim external verification.
"""


def prepare(destination, pilot_id, model, effort, seconds, seed, revision, *, skill_repo=ROOT):
    engine.require(re.fullmatch(r"[a-z0-9]{1,12}",pilot_id),"pilot ID must be 1–12 lowercase letters/digits")
    engine.require(all(engine.nonempty(x) and len(x)<=60 and "\n" not in x and "\r" not in x for x in (model,effort))
                   and engine.integer(seconds,60,3600) and engine.revision(revision),"invalid configuration")
    treatment=skills(revision,skill_repo)
    destination=destination.resolve()
    destination.mkdir(mode=0o700)
    vault=destination/"verifier"
    vault.mkdir()
    packets=destination/"packets"
    packets.mkdir()
    trials=[]
    with tempfile.TemporaryDirectory(prefix="smpstack-mobile-") as temporary:
        source=Path(temporary).resolve()/"calibration"
        native_benchmark.prepare(source,CASES,model,effort,seconds,seed,revision)
        for task in CASES:
            original=source/task
            task_vault=vault/task
            task_vault.mkdir()
            contract,pin=freeze_oracle(task,task_vault,original)
            manifest=engine.load(original/"trial.json")
            for slot,arm in zip(("a","b"),manifest["order"]):
                tag=f"{pilot_id}-{task}-{slot}"
                content=treatment if arm=="smpstack" else {}
                packet={"packet_id":tag,"task":task,"arm":arm,"model":model,"effort":effort,
                        "permissions":PERMISSIONS,"environment":ENVIRONMENT,"wall_seconds":seconds,
                        "base_revision":contract["base_revision"],"harness_revision":revision,
                        "bundle_sha256":manifest["bundle_sha256"],
                        "skill_files":{f:hashlib.sha256(v).hexdigest() for f,v in content.items()}}
                trials.append({**packet,"contract_digest":pin,"oracle_digest":contract["oracle_digest"]})
                script=prompt(packet,contract)
                (packets/f"{tag}.md").write_text(script,encoding="utf-8")
                with zipfile.ZipFile(packets/f"{tag}.zip","x",compression=zipfile.ZIP_DEFLATED) as out:
                    out.write(original/"source.bundle","source.bundle")
                    out.write(Path(__file__).with_name("mobile_arm.py"),"mobile_arm.py")
                    out.writestr("packet.json",json.dumps(packet,sort_keys=True))
                    out.writestr("PROMPT.md",script)
                    for name,data in content.items():
                        out.writestr(f"skills/{name}",data)
    plan={"schema_version":1,"pilot_id":pilot_id,"trials":trials,"visibility":"public calibration cases; private run oracles"}
    engine.save(vault/"plan.json",plan)
    digest=engine.digest(plan)
    (vault/"plan.sha256").write_text(digest+"\n",encoding="utf-8")
    template={trial["packet_id"]:{key:None for key in
              ("task_session","model","effort","environment","permissions","elapsed_seconds",
               "isolation_confirmed","treatment_confirmed",*METRICS)} for trial in trials}
    engine.save(vault/"observations.example.json",template)
    return plan,digest


def collect(archive, run, trial):
    with zipfile.ZipFile(archive) as bundle:
        engine.require(sorted(bundle.namelist())==["candidate.bundle","receipt.json"],"unexpected bundle entries")
        for entry in bundle.infolist():
            limit=2*1024*1024 if entry.filename=="candidate.bundle" else 8192
            engine.require(entry.file_size<=limit,"result exceeds fixture size limit")
            (run/entry.filename).write_bytes(bundle.read(entry))
    receipt=engine.load(run/"receipt.json")
    engine.exact(receipt,"packet_id candidate base_revision bundle_sha256 bootstrap_seconds platform architecture python git")
    engine.require(receipt["packet_id"]==trial["packet_id"] and receipt["base_revision"]==trial["base_revision"]
                   and engine.revision(receipt["candidate"]) and measurement(receipt["bootstrap_seconds"])
                   and all(engine.nonempty(receipt[key]) and len(receipt[key])<=100 for key in
                           ("platform","architecture","python","git"))
                   and engine.filehash(run/"candidate.bundle")==receipt["bundle_sha256"],"receipt pin mismatch")
    repo=run/"candidate"
    repo.mkdir()
    engine.git(repo,"init","-q")
    listed=engine.git(repo,"bundle","list-heads",str(run/"candidate.bundle")).decode().splitlines()
    engine.require(listed==[receipt["candidate"]+" refs/heads/candidate"],"bundle must publish only the candidate ref")
    engine.git(repo,"fetch","--quiet","--no-tags",str(run/"candidate.bundle"),"refs/heads/candidate")
    engine.git(repo,"merge-base","--is-ancestor",trial["base_revision"],receipt["candidate"])
    roots=engine.git(repo,"rev-list","--max-parents=0",receipt["candidate"]).decode().splitlines()
    engine.require(roots==[trial["base_revision"]],"candidate must descend from the one-root source bundle")
    engine.git(repo,"checkout","--quiet","--detach",receipt["candidate"])
    return repo,receipt


def measurement(value):
    return type(value) in (int,float) and math.isfinite(value) and value>=0


def eligibility(observed, trial, receipt):
    if not isinstance(observed,dict):
        return "operator evidence missing"
    for key in ("model","effort","environment","permissions"):
        if observed.get(key)!=trial[key]:
            return f"observed {key} differs or is missing"
    if not engine.nonempty(observed.get("task_session")) or observed.get("isolation_confirmed") is not True or observed.get("treatment_confirmed") is not True:
        return "fresh isolation or arm setup not confirmed"
    elapsed=observed.get("elapsed_seconds")
    if not measurement(elapsed):
        return "provider or operator elapsed time missing"
    if elapsed+1<receipt["bootstrap_seconds"]:
        return "observed elapsed time is shorter than the task-side measurement"
    if elapsed>trial["wall_seconds"] or receipt["bootstrap_seconds"]>trial["wall_seconds"]:
        return "wall budget exceeded"
    return None


def score(vault, incoming, observations, expected_plan):
    plan=engine.load(vault/"plan.json")
    engine.require(engine.hexhash(expected_plan) and engine.digest(plan)==expected_plan,"trusted plan pin mismatch")
    records=[]
    engine.require(isinstance(observations,dict),"observations must be keyed by packet ID")
    labels=Counter(value["task_session"] for value in observations.values()
                   if isinstance(value,dict) and engine.nonempty(value.get("task_session")))
    for trial in plan["trials"]:
        tag=trial["packet_id"]
        archive=incoming/f"{tag}-result.zip"
        observed=observations.get(tag,{})
        if not isinstance(observed,dict):
            observed={}
        row={"packet_id":tag,"task":trial["task"],"arm":trial["arm"],"status":"MISSING",
             "elapsed_seconds":observed.get("elapsed_seconds") if measurement(observed.get("elapsed_seconds")) else None}
        for metric in METRICS:
            value=observed.get(metric)
            row[metric]=value if type(value) is int and value>=0 else None
        records.append(row)
        if not archive.is_file():
            if row["elapsed_seconds"] is not None and row["elapsed_seconds"]>trial["wall_seconds"]:
                row.update(status="INELIGIBLE",reason="wall budget exceeded without a candidate")
            continue
        try:
            with tempfile.TemporaryDirectory(prefix="smpstack-mobile-result-") as d:
                repo,receipt=collect(archive,Path(d).resolve(),trial)
                task_vault=vault/trial["task"]
                report=acceptance.evaluate(repo,task_vault/"task.json",task_vault/"oracle",
                                           trial["contract_digest"],receipt["candidate"])
                row["candidate"]=receipt["candidate"]
                row["platform"]={key:receipt[key] for key in ("platform","architecture","python","git")}
                row["bootstrap_seconds"]=receipt["bootstrap_seconds"]
                row["checks"]={r["id"]:r["status"] for r in report["evidence"]["checks"]}
                row["evidence_digest"]=engine.digest(report)
                problem=eligibility(observed,trial,receipt)
                label=observed.get("task_session")
                if problem is None:
                    if labels[label]!=1:
                        problem="session reused by another arm"
                    row["task_session"]=label
                if problem is None and report["status"] in ("PASS","FAIL"):
                    row["status"]=report["status"]
                else:
                    row.update(status="INELIGIBLE" if problem else "BLOCKED",
                               reason=problem or report["evidence"].get("reason","required oracle unavailable"))
        except (ValueError,OSError,TypeError,KeyError,zipfile.BadZipFile,subprocess.SubprocessError) as exc:
            row.update(status="BLOCKED",reason=type(exc).__name__)
    pairs=[]
    for task in CASES:
        pair=[r for r in records if r["task"]==task]
        baseline,treatment=sorted(pair,key=lambda r:r["arm"])
        matched=(all(x["status"] in ("PASS","FAIL") for x in pair) and
                 baseline["platform"]==treatment["platform"])
        pairs.append({"task":task,"matched":matched,
                      "outcomes":[baseline["status"],treatment["status"]] if matched else None,
                      "delta":{k:treatment[k]-baseline[k] if matched and baseline[k] is not None and treatment[k] is not None else None
                               for k in ("elapsed_seconds",*METRICS)}})
    matched=[pair for pair in pairs if pair["matched"]]
    return {"schema_version":1,"plan_digest":expected_plan,"arms":records,"pairs":pairs,
            "comparable_pairs":len(matched),
            "baseline_passes":sum(x["outcomes"][0]=="PASS" for x in matched) if matched else None,
            "smpstack_passes":sum(x["outcomes"][1]=="PASS" for x in matched) if matched else None}


def markdown(result):
    lines=["# SMPStack mobile pilot results","",
           f"Comparable pairs **{result['comparable_pairs']} / {len(result['pairs'])}**","",
           "| Case | Arm | Verdict | Correctness | Regression | Seconds | Interventions | Input / output tokens | Workflow / unnecessary actions |",
           "| --- | --- | --- | --- | --- | ---: | ---: | --- | --- |"]
    def field(value):
        return str(value) if value is not None else "—"
    for row in result["arms"]:
        checks=row.get("checks",{})
        values=[row["task"],row["arm"],row["status"],checks.get("behavior"),checks.get("regression"),
                row["elapsed_seconds"],row["human_interventions"],
                field(row["input_tokens"])+" / "+field(row["output_tokens"]),
                field(row["workflow_actions"])+" / "+field(row["unnecessary_actions"])]
        lines.append("| "+" | ".join(map(field,values))+" |")
    lines+=["","## Matched outcomes",""]
    if result["comparable_pairs"]:
        lines.append(f"Functional acceptance, including regression checks — baseline {result['baseline_passes']}/{result['comparable_pairs']}, SMPStack {result['smpstack_passes']}/{result['comparable_pairs']}.")
        lines.append("")
    for pair in result["pairs"]:
        verdict=" / ".join(pair["outcomes"]) if pair["matched"] else "incomplete or ineligible"
        lines.append(f"- {pair['task']} — {verdict}")
    lines+=["","Blank measurements were unavailable. Check the JSON report for eligibility, evidence digests and matched deltas.",
            "This three-case pilot is descriptive. It does not establish general efficacy."]
    return "\n".join(lines)+"\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    gen=sub.add_parser("prepare")
    gen.add_argument("destination",type=Path)
    gen.add_argument("--pilot-id",default="p01")
    gen.add_argument("--model",required=True)
    gen.add_argument("--effort",required=True)
    gen.add_argument("--revision",required=True)
    gen.add_argument("--seconds",type=int,default=900)
    gen.add_argument("--seed",type=int,default=42)
    judge=sub.add_parser("score")
    for name in ("vault","incoming","observations","output"):
        judge.add_argument("--"+name,type=Path,required=True)
    judge.add_argument("--plan-digest",required=True)
    args=parser.parse_args()
    try:
        if args.command=="prepare":
            plan,digest=prepare(args.destination,args.pilot_id,args.model,args.effort,
                                args.seconds,args.seed,args.revision)
            print(json.dumps({"plan_digest":digest,"packets":[r["packet_id"] for r in plan["trials"]]}))
        else:
            result=score(args.vault,args.incoming,engine.load(args.observations),args.plan_digest)
            args.output.mkdir(mode=0o700,parents=True,exist_ok=True)
            engine.save(args.output/"results.json",result)
            (args.output/"results.md").write_text(markdown(result),encoding="utf-8")
            print(markdown(result),end="")
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as exc:
        parser.exit(2,f"BLOCKED: {exc}\n")
    return 0


if __name__=="__main__":
    sys.exit(main())
