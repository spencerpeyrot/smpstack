#!/usr/bin/env python3
"""Manual worker batch for a live serial write lease. No model calls or sandbox."""
import argparse, json, os, pathlib, subprocess, sys, time
import engine as e


def clean(path):
    return not e.git(path,'status','--porcelain=v1','--untracked-files=all')


def common(path):
    return (path / e.git(path,'rev-parse','--git-common-dir').decode().strip()).resolve()


def validate_plan(plan,node):
    e.exact(plan,'workers'); workers=plan['workers']; e.require(isinstance(workers,list) and 2<=len(workers)<=4,'2–4 workers required')
    seen=set(); scopes=[]
    for w in workers:
        e.exact(w,'id instruction write_scope'); i=w['id']; s=w['write_scope']
        e.require(e.identifier(i) and i not in seen and i!='integration' and e.nonempty(w['instruction']),'invalid worker'); seen.add(i)
        e.require(isinstance(s,list) and bool(s) and all(e.safe_path(p) for p in s),'invalid worker scope')
        for p in s:
            e.require(any(p==a or p.startswith(a+'/') for a in node['write_scope']),'worker scope outside parent node')
            e.require(not any(e.overlap(p,a) for a in scopes),'overlapping worker scope')
        scopes.extend(s)
    return {w['id']:w for w in workers}


def check_worker(root,base,rev,scope):
    e.require(e.revision(rev) and rev!=base,'worker must produce a new commit')
    e.require(e.git(root,'cat-file','-t',rev).strip()==b'commit','not a commit')
    e.git(root,'merge-base','--is-ancestor',base,rev)
    paths=e.git(root,'diff','--name-only','--no-renames','-z',base,rev,'--').decode().split('\0')
    paths=list(filter(None,paths)); e.require(bool(paths),'empty worker diff')
    e.require(all(e.safe_path(p) and any(p==a or p.startswith(a+'/') for a in scope) for p in paths),'worker changed unowned paths')
    return paths


def worktree(root,path,base):
    e.require(not path.is_symlink(),'symlink worktree')
    if not path.exists(): e.git(root,'worktree','add','--detach',str(path),base)
    e.require(path.is_dir() and e.git(path,'rev-parse','--show-toplevel').decode().strip()==str(path) and common(path)==common(root),'not a managed repository worktree')
    try: e.git(path,'symbolic-ref','-q','HEAD')
    except subprocess.CalledProcessError as exc: e.require(exc.returncode==1,'cannot inspect detached HEAD')
    else: raise e.Invalid('worker must use detached HEAD')
    return path


def command(a):
    e.require(not a.batch.is_symlink() and not a.state.is_symlink(),'batch and state roots must not be symlinks')
    root=a.repo.resolve(); state=a.state.resolve(); batch=a.batch.resolve()
    e.require(e.git(root,'rev-parse','--show-toplevel').decode().strip()==str(root),'use repo root')
    e.require(root not in batch.parents and batch!=root,'batch must be outside the repository')
    e.require(state not in (batch,batch/'batch.json') and batch not in state.parents and root not in state.parents,'state must be outside batch and repo')
    e.require(batch not in root.parents,'batch must not contain parent repo')
    with e.lock(state):
        doc=e.load(state); s=e.replay(doc); c=doc['contract']; nodes=e.validate_graph(c,doc['graph']); active=s['active']
        e.require(s['status']=='RUNNING' and active and active['lease']==a.lease and e.PRIMITIVES[nodes[active['node']]['primitive_id']][0]=='write','live parent write lease required')
        e.require(time.time()<s['started']+c['budgets']['wall_seconds'],'parent deadline exceeded')
        node=nodes[active['node']]; base=e.head(root)
        e.require(clean(root) and e.tree_snapshot(root,doc['schema_version'])==active['snapshot'],'parent worktree changed; do not integrate into unrelated changes')
        batch.mkdir(mode=0o700,parents=True,exist_ok=True); meta=batch/'batch.json'
        with e.lock(meta):
            binding={'repo':str(root),'state':str(state),'lease':a.lease,'node':node['id'],'base':base,'contract_digest':e.digest(c)}
            if a.cmd=='init' and not meta.exists():
                plan=e.load(a.plan); validate_plan(plan,node); e.require(not any(p.name!='batch.json.lock' for p in batch.iterdir()),'batch directory must be empty')
                data={'binding':binding,'plan':plan,'collected':{},'integrated':None}; e.save(meta,data)
            else:
                data=e.load(meta); e.require(data['binding']==binding,'stale or mismatched batch'); validate_plan(data['plan'],node)
                if a.cmd=='init': e.require(e.load(a.plan)==data['plan'],'plan changed')
            workers=validate_plan(data['plan'],node)
            if a.cmd=='init':
                for i in workers:
                    p=worktree(root,batch/i,base)
                    if i not in data['collected']: e.require(e.head(p)==base and clean(p),'existing worker has edits; resume manually without init')
            elif a.cmd=='collect':
                e.require(data['integrated'] is None and a.worker in workers and a.worker not in data['collected'],'unknown, already collected or sealed worker')
                p=batch/a.worker; e.require(p.exists(),'worker worktree missing'); worktree(root,p,base)
                e.require(clean(p) and e.head(p)==a.revision,'worker must be clean at submitted revision')
                paths=check_worker(root,base,a.revision,workers[a.worker]['write_scope']); data['collected'][a.worker]={'revision':a.revision,'paths':paths}; e.save(meta,data)
            elif a.cmd=='integrate':
                e.require(set(data['collected'])==set(workers),'all workers must be collected')
                if data['integrated'] is not None:
                    e.require(e.head(batch/'integration')==data['integrated'] and clean(batch/'integration'),'integrated candidate changed'); return report(data,batch)
                p=worktree(root,batch/'integration',base); e.require(e.head(p)==base and clean(p),'interrupted integration; preserve and inspect worktree, do not reset automatically')
                for i,w in sorted(workers.items()):
                    r=data['collected'][i]['revision']; check_worker(root,base,r,w['write_scope'])
                    wp=batch/i; e.require(wp.exists() and not wp.is_symlink() and common(wp)==common(root) and e.head(wp)==r and clean(wp),'worker changed after collection')
                    patch=e.git(root,'diff','--binary','--full-index','--no-renames',base,r,'--')
                    # Do not write to a preexisting path; Git apply uses stdin instead.
                    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}; env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_NO_REPLACE_OBJECTS='1')
                    subprocess.run(['git','-c','core.hooksPath='+os.devnull,'apply','--index','--binary','-'],cwd=p,input=patch,env=env,check=True,capture_output=True,timeout=30)
                e.require(e.head(root)==base and clean(root) and e.tree_snapshot(root,doc['schema_version'])==active['snapshot'],'parent changed during integration')
                e.git(p,'-c','user.name=Devstack integration','-c','user.email=devstack@localhost','-c','commit.gpgSign=false','commit','-m','Integrate Devstack worker batch')
                r=e.head(p); e.check_candidate(root,c,r); check_worker(root,base,r,node['write_scope']); e.require(clean(p),'integration is dirty'); data['integrated']=r; e.save(meta,data)
            return report(data,batch)


def report(data,batch):
    return {'binding':data['binding'],'workers':[dict(w,path=str(batch/w['id']),collected=data['collected'].get(w['id'])) for w in data['plan']['workers']], 'integrated_revision':data['integrated'],'status':'INTEGRATED_UNVERIFIED' if data['integrated'] else 'OPEN','trust':'manual worker claims; worktrees are not security sandboxes; candidate requires parent verification'}


def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('init','status','collect','integrate'):
        a=sub.add_parser(cmd); a.add_argument('--repo',type=pathlib.Path,default=pathlib.Path.cwd()); a.add_argument('--state',type=pathlib.Path,required=True); a.add_argument('--batch',type=pathlib.Path,required=True); a.add_argument('--lease',required=True)
        if cmd=='init': a.add_argument('plan',type=pathlib.Path)
        if cmd=='collect': a.add_argument('worker'); a.add_argument('revision')
    try: print(json.dumps(command(p.parse_args()),indent=2)); return 0
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as exc: print(json.dumps({'status':'BLOCKED','reason':str(exc)})); return 2
if __name__=='__main__': sys.exit(main())
