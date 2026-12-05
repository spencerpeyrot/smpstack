#!/usr/bin/env python3
"""Start or export one offline pilot arm. This file travels with the task packet."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import time
import zipfile

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(root, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.check_output(["git", "-c", "core.hooksPath="+os.devnull, *args],
                                   cwd=root, env=env, text=True, timeout=30).strip()


def start(run, packet):
    bundle = HERE / "source.bundle"
    require(sha(bundle) == packet["bundle_sha256"], "source bundle pin mismatch")
    run.mkdir(mode=0o700)
    repo = run / "checkout"
    git(run,"clone","--quiet","--branch","main",str(bundle),str(repo))
    git(repo,"remote","remove","origin")
    git(repo,"switch","--quiet","-c","candidate")
    require(git(repo,"rev-parse","HEAD") == packet["base_revision"], "source revision mismatch")
    require(git(repo,"rev-list","--count","HEAD") == "1", "source must have a single root commit")
    if packet["skill_files"]:
        skills = HERE / "skills"
        copied = run / "skills"
        for name, digest in packet["skill_files"].items():
            source = skills / name
            require(source.is_file() and sha(source) == digest, "skill content pin mismatch")
        shutil.copytree(skills,copied)
    state = dict(packet_id=packet["packet_id"], started=time.monotonic(),
                 platform=platform.system(), architecture=platform.machine(),
                 python=platform.python_version(), git=git(repo,"--version"))
    (run/"started.json").write_text(json.dumps(state),encoding="utf-8")
    return repo


def finish(run, packet):
    state=json.loads((run/"started.json").read_text(encoding="utf-8"))
    require(state["packet_id"] == packet["packet_id"], "run does not match packet")
    repo=run/"checkout"
    require(not git(repo,"status","--porcelain=v1","--untracked-files=all"), "commit the candidate and clean checkout")
    require(git(repo,"symbolic-ref","HEAD") == "refs/heads/candidate", "use the candidate branch")
    rev=git(repo,"rev-parse","HEAD")
    git(repo,"merge-base","--is-ancestor",packet["base_revision"],rev)
    archive=run/f'{packet["packet_id"]}-result.zip'
    with tempfile.TemporaryDirectory(prefix=".finishing-",dir=run) as temp:
        folder=Path(temp)
        bundle=folder/"candidate.bundle"
        git(repo,"bundle","create",str(bundle),"refs/heads/candidate")
        require(git(repo,"bundle","list-heads",str(bundle))==rev+" refs/heads/candidate",
                "candidate changed during export")
        receipt={key:state[key] for key in ("platform","architecture","python","git")}
        receipt.update(packet_id=packet["packet_id"],candidate=rev,base_revision=packet["base_revision"],
                       bundle_sha256=sha(bundle),bootstrap_seconds=round(time.monotonic()-state["started"],3))
        staged=folder/"result.zip"
        with zipfile.ZipFile(staged,"x",compression=zipfile.ZIP_DEFLATED) as out:
            out.write(bundle,"candidate.bundle")
            out.writestr("receipt.json",json.dumps(receipt,sort_keys=True))
        os.link(staged,archive)
    return archive


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("start","finish"))
    parser.add_argument("run",type=Path)
    args=parser.parse_args()
    packet=json.loads((HERE/"packet.json").read_text(encoding="utf-8"))
    run=args.run.resolve()
    try:
        result=start(run,packet) if args.command=="start" else finish(run,packet)
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        parser.exit(2,f"{exc}\n")
    print(result)


if __name__=="__main__":
    main()
