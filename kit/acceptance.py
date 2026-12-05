#!/usr/bin/env python3
"""External acceptance entry point. Execute only from a trusted copy in an isolated runner."""
import argparse, json, pathlib, subprocess, sys
import engine as e

def evaluate(repo,contract,oracle,expected_contract,expected_revision):
    repo=repo.resolve(); contract=contract.resolve(); oracle=oracle.resolve()
    e.require(repo not in pathlib.Path(__file__).resolve().parents,'verifier must be outside candidate repository')
    e.require(repo not in contract.parents and repo not in oracle.parents and oracle!=repo,'contract/oracle must be outside candidate repository')
    e.require(e.git(repo,'rev-parse','--show-toplevel').decode().strip()==str(repo),'use candidate repository root')
    c=e.validate_contract(e.load(contract)); e.require(e.hexhash(expected_contract) and e.digest(c)==expected_contract,'trusted contract pin mismatch')
    e.require(e.revision(expected_revision) and e.head(repo)==expected_revision,'expected candidate revision mismatch')
    before=e.tree_snapshot(repo)
    ev=e.evidence(repo,c,expected_revision,oracle,e.timestamp()+c['budgets']['wall_seconds'])
    if e.tree_snapshot(repo)!=before:
        ev.update(status='BLOCKED',reason='candidate checkout changed during verification')
    status='NEEDS_APPROVAL' if ev['status']=='PASS' and c['risk']=='high' else ev['status']
    return {'schema_version':1,'contract_digest':expected_contract,'candidate':expected_revision,'status':status,'evidence':ev,'approval_required':c['risk']=='high','trust':'external entry point; trusted deployment and isolation must be configured separately'}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--repo',type=pathlib.Path,required=True); p.add_argument('--contract',type=pathlib.Path,required=True); p.add_argument('--oracle',type=pathlib.Path,required=True); p.add_argument('--contract-digest',required=True); p.add_argument('--revision',required=True); a=p.parse_args()
    try:
        result=evaluate(a.repo,a.contract,a.oracle,a.contract_digest,a.revision); print(json.dumps(result,indent=2)); return {'PASS':0, 'NEEDS_APPROVAL':3}.get(result['status'],1)
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError) as exc: print(json.dumps({'status':'BLOCKED','reason':str(exc)})); return 2
if __name__=='__main__': sys.exit(main())
