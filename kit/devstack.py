#!/usr/bin/env python3
"""Portable routing and trusted check runner. No model calls or automatic writes."""
import argparse, hashlib, json, pathlib, re, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent

def route(kind, risk, uncertain=False, parallel=False):
    if kind == 'research':
        return {'tier': 'read-only', 'skills': ['dev-discovery'], 'parallel_if_supported': False, 'write': False}
    if kind == 'tiny' and risk == 'low' and not uncertain and not parallel:
        return {'tier': 'tiny', 'skills': [], 'parallel_if_supported': False, 'write': True}
    skills = {'tiny': [], 'bug': ['dev-debug'], 'feature': ['dev-discovery'], 'refactor': ['dev-discovery','dev-architecture'], 'greenfield': ['dev-architecture'], 'optimization': ['dev-discovery','dev-debug']}[kind]
    tier = 'complex' if risk == 'high' or uncertain or parallel or kind in ('refactor','greenfield','optimization') else 'standard'
    if tier == 'complex': skills += ['verification-first']
    if uncertain and 'dev-discovery' not in skills: skills.insert(0,'dev-discovery')
    if parallel: skills += ['parallel-workstreams']
    skills += ['dev-review']
    if risk == 'high': skills += ['release-decision']
    return {'tier': tier, 'skills': skills, 'parallel_if_supported': parallel, 'write': True}

def config(path):
    raw = path.read_bytes(); checks = json.loads(raw)['checks']; seen=set()
    if not isinstance(checks,list) or not checks: raise ValueError('at least one check required')
    for c in checks:
        name=c['id']; argv=c['argv']; timeout=c.get('timeout_seconds',300)
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_-]+',name) or name in seen: raise ValueError('invalid/duplicate check ID')
        if not isinstance(argv,list) or not argv or not all(isinstance(s,str) and s and '\0' not in s for s in argv): raise ValueError('invalid argv')
        if type(timeout) is not int or not 1<=timeout<=3600: raise ValueError('invalid timeout')
        seen.add(name)
    return checks, hashlib.sha256(raw).hexdigest()

def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,stderr=subprocess.DEVNULL)

def snapshot():
    # Includes tracked diff and untracked names, not untracked file contents.
    return {'head':git('rev-parse','HEAD').decode().strip(), 'tracked_diff_sha256':hashlib.sha256(git('diff','--binary','HEAD','--')).hexdigest(), 'status_sha256':hashlib.sha256(git('status','--porcelain=v1','-z','--untracked-files=all')).hexdigest()}

def verify():
    path=ROOT/'.devstack/checks.json'
    try: checks,digest=config(path); before=snapshot()
    except (OSError,ValueError,TypeError,KeyError,subprocess.CalledProcessError) as e:
        print(json.dumps({'status':'BLOCKED','reason':str(e)})); return 2
    records=[]
    for c in checks:
        t=time.monotonic(); code=None; status='FAIL'
        try:
            # No implicit shell. Explicitly configured commands still execute arbitrary trusted repo code.
            result=subprocess.run(c['argv'],cwd=ROOT,timeout=c.get('timeout_seconds',300),check=False,stdout=sys.stderr,stderr=sys.stderr)
            code=result.returncode; status='PASS' if code==0 else 'FAIL'
        except subprocess.TimeoutExpired: status='TIMEOUT'
        except OSError: status='NOT RUN'
        records.append({'id':c['id'],'status':status,'exit_code':code,'seconds':round(time.monotonic()-t,3)})
    try: after=snapshot(); unchanged=(before==after and hashlib.sha256(path.read_bytes()).hexdigest()==digest)
    except (OSError,subprocess.CalledProcessError): after=None; unchanged=False
    ok=unchanged and all(x['status']=='PASS' for x in records)
    print(json.dumps({'status':'CHECKS_PASSED' if ok else 'FAILED','config_sha256':digest,'before':before,'after':after,'tracked_state_unchanged':unchanged,'checks':records,'limitations':'Snapshot excludes ignored files and untracked file contents; checks do not prove acceptance or authorization.'},indent=2))
    return 0 if ok else 1

def main():
    p=argparse.ArgumentParser(); s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('route'); a.add_argument('--kind',required=True,choices=['tiny','bug','feature','refactor','research','greenfield','optimization']); a.add_argument('--risk',required=True,choices=['low','medium','high']); a.add_argument('--uncertain',action='store_true'); a.add_argument('--parallel',action='store_true'); s.add_parser('verify')
    args=p.parse_args()
    if args.cmd=='route': print(json.dumps(route(args.kind,args.risk,args.uncertain,args.parallel),indent=2)); return 0
    return verify()
if __name__=='__main__': sys.exit(main())
