#!/usr/bin/env python3
"""Opt-in paired headless-driver pilot. No model execution without --authorize.
A plain Codex session vs the autonomous driver, not the entire plugin/skill ecosystem.
"""
import argparse, json, os, pathlib, random, shutil, sys, time, types, subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'kit'))
import engine as e, autonomous as auto, parallel as p
import capabilities as runtime
from compare import compare

def pilot(a):
    e.require(a.authorize,'explicit --authorize required for model usage'); e.require(os.environ.get('DEVSTACK_CHILD')!='1','do not nest benchmark model calls')
    e.require(e.nonempty(a.model) and e.integer(a.trials,1,10) and e.integer(a.max_calls,2,32) and e.integer(a.call_timeout,1,3600),'invalid benchmark parameters')
    root=a.repo.resolve(); oracle=a.oracle.resolve(); out=a.output.absolute(); contract=a.contract.resolve(); c=e.validate_contract(e.load(contract))
    e.require(c['risk']!='high','use low/medium risk pilot tasks')
    e.require(set(c['allowed_capabilities'])=={'read','write','check'},'pilot requires read/write/check')
    e.require(out==out.resolve() and not out.exists() and all(out!=x and x not in out.parents and out not in x.parents for x in (root,oracle)),'new separate output directory required')
    e.require(root not in contract.parents and root not in oracle.parents and oracle!=root,'trusted inputs must be external')
    e.require(e.git(root,'rev-parse','--show-toplevel').decode().strip()==str(root) and e.head(root)==c['base_revision'] and p.clean(root),'clean source baseline required')
    e.require(not any((root/x).exists() for x in ('.devstack','.agents/skills')),'use a plain benchmark fixture without installed Devstack skills')
    exe=shutil.which(a.codex); e.require(exe,'Codex CLI not found'); exe=str(pathlib.Path(exe).resolve())
    ev=e.evidence(root,c,c['base_revision'],oracle,e.timestamp()+c['budgets']['wall_seconds']); e.require(ev['status']=='FAIL','fixture must have a failing baseline oracle')
    before=e.tree_snapshot(root); out.mkdir(mode=0o700,parents=True); rows=[]; rng=random.Random(a.seed)
    common={'task':c['task_id'],'model':a.model,'base_revision':c['base_revision'],'budget':{'wall_seconds':c['budgets']['wall_seconds'],'max_calls':a.max_calls,'call_timeout':a.call_timeout},'oracle_version':c['oracle_digest'],'contract_digest':e.digest(c)}
    blocker=None
    try:
        runtime.require_login(runtime.cli_status(exe,root))
    except runtime.RuntimeBlocked as exc:
        blocker=exc.code
    for trial in range(1,a.trials+1):
        arms=['baseline','devstack']; rng.shuffle(arms)
        for arm in arms:
            start=time.time(); folder=out/f'{trial}-{arm}'
            report={}
            try:
                if blocker:
                    raise runtime.RuntimeBlocked(blocker,'model calls stopped after CLI authentication or access blocker')
                if arm=='baseline':
                    folder.mkdir(); candidate=folder/'candidate'; auto.clone(root,candidate,c['base_revision']); deadline=start+c['budgets']['wall_seconds']
                    prompt=c['objective']+'\n'+json.dumps({'acceptance':c['acceptance'],'write_scope':c['scope_in'],'excluded':c['scope_out']})+'\nLeave changes uncommitted. Do not deploy, push or modify acceptance. Run relevant checks.'
                    env=runtime.child_environment()
                    remaining=deadline-time.time(); e.require(remaining>0,'baseline budget exhausted')
                    report['calls']=1
                    r=runtime.run_codex([exe,'exec','--sandbox','workspace-write','--json','--model',a.model,'--',prompt],candidate,env,min(remaining,a.call_timeout))
                    report['process']=r
                    runtime.require_process(r,'baseline CLI'); rev=auto.commit(candidate,c['base_revision'],c,c['scope_in']); evidence=e.evidence(candidate,c,rev,oracle,deadline)
                    status={'PASS':'VERIFIED','FAIL':'FAILED','BLOCKED':'BLOCKED'}[evidence['status']]; report={'status':status,'candidate':rev,'calls':1,'oracle':evidence,'process':r}
                else:
                    args=types.SimpleNamespace(repo=root,contract=contract,oracle=oracle,run=folder,workers=None,codex=exe,model=a.model,max_calls=a.max_calls,call_timeout=a.call_timeout,authorize=True)
                    report=auto.run(args); status=report['status']; blocker=report.get('blocker')
                e.require(e.tree_snapshot(root)==before,'source changed during benchmark')
            except runtime.RuntimeBlocked as exc:
                blocker=exc.code; report.update(status='BLOCKED',reason=str(exc),blocker=blocker); status='BLOCKED'
            except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as exc:
                report.update(status='BLOCKED',reason=str(exc)); status='BLOCKED'
            folder.mkdir(exist_ok=True); e.save(folder/'benchmark-report.json',report)
            # Score both arms on the same pinned oracle; keep review/readiness separate.
            last=report.get('oracle') if arm=='baseline' else next((x['evidence'] for x in reversed(report.get('events',[])) if x['event']=='oracle' and x['evidence']['candidate']==report.get('candidate')),None)
            oracle_status=last.get('status') if last else None
            rows.append({**common,'trial':trial,'arm':arm,'accepted':oracle_status=='PASS' if oracle_status in ('PASS','FAIL') and status in ('VERIFIED','FAILED') else None,'status':status,'oracle_status':oracle_status,'release_ready':status=='VERIFIED','seconds':round(time.time()-start,3),'calls':report.get('calls',0) if report.get('blocker') else report.get('calls'),'blocker':report.get('blocker')})
            e.save(out/'results.json',rows)
            if e.tree_snapshot(root)!=before: raise e.Invalid('source changed; benchmark stopped')
    result={'status':'INCOMPLETE' if any(r['status'] not in ('VERIFIED','FAILED') or r['oracle_status'] not in ('PASS','FAIL') for r in rows) else 'COMPLETE','rows':rows,'seed':a.seed,'limitations':'Single native session baseline versus headless driver; same wall cap and per-call cap, unequal actual calls; no token/cost equivalence or native plugin/cloud claim. Use isolated credentials/config and disable other harnesses. Blocked trials not scored.'}
    if result['status']=='COMPLETE': result['comparison']=compare(rows)
    e.save(out/'summary.json',result); return result

def main():
    q=argparse.ArgumentParser(description=__doc__)
    for k in ('repo','contract','oracle','output'): q.add_argument('--'+k,type=pathlib.Path,required=True)
    q.add_argument('--model',required=True); q.add_argument('--codex',default='codex'); q.add_argument('--trials',type=int,default=3); q.add_argument('--seed',type=int,default=42); q.add_argument('--max-calls',type=int,default=6); q.add_argument('--call-timeout',type=int,default=300); q.add_argument('--authorize',action='store_true')
    try:
        r=pilot(q.parse_args()); print(json.dumps(r,indent=2)); return 0 if r['status']=='COMPLETE' else 1
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as exc: print(json.dumps({'status':'BLOCKED','reason':str(exc)})); return 2
if __name__=='__main__': sys.exit(main())
