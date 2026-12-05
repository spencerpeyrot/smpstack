#!/usr/bin/env python3
"""Reviewed project lessons. Local records, not automatic instructions or trusted attestation."""
import argparse, datetime, pathlib, sys, json
import engine as e

KINDS={'convention','architecture','failure','verification','capability'}
def lesson(x):
    keys='project kind title observation applicability revision evidence_digest tags'
    if isinstance(x,dict) and 'recheck_after' in x:
        keys+=' recheck_after'
        date=x['recheck_after']
        e.require(isinstance(date,str) and datetime.date.fromisoformat(date).isoformat()==date,
                  'recheck_after must use YYYY-MM-DD')
    e.exact(x,keys)
    e.require(e.identifier(x['project']) and x['kind'] in KINDS and e.revision(x['revision']) and e.hexhash(x['evidence_digest']),'invalid lesson identity')
    for k,limit in [('title',160),('observation',2000),('applicability',500)]:
        e.require(e.nonempty(x[k]) and len(x[k])<=limit,'invalid '+k)
    e.require(e.unique_ids(x['tags']) and 1<=len(x['tags'])<=12,'invalid tags')
    return x

def read_store(path):
    if not path.exists(): return {'schema_version':1,'pending':{},'approved':{},'retired':{}}
    x=e.load(path); e.exact(x,'schema_version pending approved retired'); e.require(x['schema_version']==1,'invalid store schema')
    seen=set()
    for k in ('pending','approved','retired'):
        e.require(isinstance(x[k],dict),'invalid store section')
        for h,v in x[k].items():
            e.require(h==e.digest(lesson(v)) and h not in seen,'modified or duplicate lesson'); seen.add(h)
    return x

def change(path,action,record=None,digest=None):
    path=path.absolute(); e.require(path==path.resolve(),'store must not traverse symlinks')
    with e.lock(path):
        x=read_store(path)
        if action=='stage':
            record=lesson(record); digest=e.digest(record)
            e.require(digest not in x['retired'],'retired lesson cannot be silently restored')
            if digest not in x['approved']: x['pending'][digest]=record
        elif action=='approve':
            e.require(digest in x['pending'],'exact reviewed digest must be pending'); x['approved'][digest]=x['pending'].pop(digest)
        elif action=='retire':
            e.require(digest in x['approved'],'lesson must be approved'); x['retired'][digest]=x['approved'].pop(digest)
        else: raise e.Invalid('invalid action')
        e.save(path,x); return digest

def retrieve(path,project,tags,limit=5):
    e.require(e.identifier(project) and e.unique_ids(tags) and bool(tags) and e.integer(limit,1,20),'invalid query')
    x=read_store(path); rows=[]
    today=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    for h,v in x['approved'].items():
        score=len(set(v['tags'])&set(tags))
        due=v.get('recheck_after')
        if v['project']==project and score and (due is None or today<due): rows.append((score,h,v))
    rows.sort(key=lambda r:(-r[0],r[1]))
    return [{'digest':h,'lesson':v} for _,h,v in rows[:limit]]

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--store',type=pathlib.Path,required=True); s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('stage'); a.add_argument('record',type=pathlib.Path)
    for name in ('approve','retire'):
        a=s.add_parser(name); a.add_argument('digest'); a.add_argument('--apply',action='store_true')
    a=s.add_parser('query'); a.add_argument('--project',required=True); a.add_argument('--tag',action='append',required=True); a.add_argument('--limit',type=int,default=5)
    s.add_parser('list'); a=p.parse_args()
    try:
        if a.cmd=='query': result=retrieve(a.store,a.project,a.tag,a.limit)
        elif a.cmd=='list': result=read_store(a.store)
        elif a.cmd=='stage': result={'staged_digest':change(a.store,'stage',record=e.load(a.record))}
        else:
            e.require(a.apply,'explicit reviewed approval/retirement requires --apply'); result={'digest':change(a.store,a.cmd,digest=a.digest),'action':a.cmd}
        print(json.dumps(result,indent=2)); return 0
    except (ValueError,OSError,KeyError,TypeError) as exc: print(json.dumps({'status':'BLOCKED','reason':str(exc)})); return 2
if __name__=='__main__': sys.exit(main())
