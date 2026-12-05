#!/usr/bin/env python3
"""Compare recorded paired trials. Does not call Codex or run agent evaluations."""
import json, sys, statistics

def compare(rows):
    pairs={}
    for r in rows:
        k=(r['task'],r['trial']); arm=r['arm']
        if arm not in ('baseline','devstack') or arm in pairs.setdefault(k,{}): raise ValueError('invalid/duplicate arm')
        if r.get('status') not in (None,'VERIFIED','FAILED') or r.get('oracle_status') not in (None,'PASS','FAIL'):
            raise ValueError('incomplete trial cannot be scored')
        if type(r['accepted']) is not bool: raise ValueError('accepted must be boolean')
        if r.get('oracle_status') is not None and r['accepted'] != (r['oracle_status']=='PASS'):
            raise ValueError('acceptance contradicts oracle')
        limit=r['budget'].get('wall_seconds') if isinstance(r['budget'],dict) else None
        if type(limit) in (int,float) and type(r.get('seconds')) in (int,float) and r['seconds']>limit:
            raise ValueError('trial exceeds wall budget')
        pairs[k][arm]=r
    if not pairs or any(set(x)!= {'baseline','devstack'} for x in pairs.values()): raise ValueError('complete matched pairs required')
    for pair in pairs.values():
        for field in ('model','base_revision','budget','oracle_version','contract_digest','effort','permissions'):
            if pair['baseline'].get(field)!=pair['devstack'].get(field): raise ValueError(f'unmatched {field}')
    n=len(pairs); out={'pairs':n,'baseline_acceptance':sum(p['baseline']['accepted'] for p in pairs.values())/n,'devstack_acceptance':sum(p['devstack']['accepted'] for p in pairs.values())/n,'wins':sum(p['devstack']['accepted'] and not p['baseline']['accepted'] for p in pairs.values()),'losses':sum(p['baseline']['accepted'] and not p['devstack']['accepted'] for p in pairs.values())}
    for field in ('human_interventions','review_minutes','tokens','seconds','calls'):
        if all(type(p[a].get(field)) in (int,float) and p[a][field]>=0 for p in pairs.values() for a in ('baseline','devstack')):
            out[field+'_mean_delta']=statistics.mean(p['devstack'][field]-p['baseline'][field] for p in pairs.values())
    return out
if __name__=='__main__': print(json.dumps(compare(json.load(open(sys.argv[1]))),indent=2))
