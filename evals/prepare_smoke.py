#!/usr/bin/env python3
"""Create an isolated, reproducible synthetic project for a real-client smoke test.
Never calls a model or modifies an existing project.
"""
import argparse, json, pathlib, shlex, shutil, subprocess, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'kit'))
import engine as e


def prepare(dest, portable=True, isolated_linux=False):
    dest=dest.absolute(); e.require(dest.resolve()==dest and not dest.exists(),'new absolute destination required'); dest.mkdir(mode=0o700,parents=True)
    repo=dest/'project'; oracle=dest/'oracle'; repo.mkdir(); oracle.mkdir()
    e.git(repo,'init','-q'); e.git(repo,'config','user.name','Devstack Smoke'); e.git(repo,'config','user.email','smoke@localhost')
    (repo/'calculator.py').write_text('def total_cents(items):\n    return sum(items) + 1\n')
    (repo/'README.md').write_text('# Synthetic smoke project\nAmounts are integer cents.\n')
    if portable:
        subprocess.run([sys.executable,str(ROOT/'manage.py'),'install',str(repo),'--apply'],check=True,capture_output=True)
        (repo/'AGENTS.md').write_text((repo/'.devstack/AGENTS.fragment.md').read_text())
    e.git(repo,'add','-A'); e.git(repo,'commit','-qm','Smoke baseline'); base=e.head(repo)
    check={'id':'totals','argv':['{python}','{oracle}/accept.py'],'timeout_seconds':10}
    if isolated_linux:
        shutil.copyfile(ROOT/'evals/isolated_totals.py',oracle/'isolated_totals.py')
        check.update(argv=['{python}','{oracle}/isolated_totals.py'],timeout_seconds=20,infra_exit_codes=[125])
    else:
        (oracle/'accept.py').write_text('import sys\nfrom pathlib import Path\nsys.path.insert(0,str(Path.cwd()))\nfrom calculator import total_cents\nassert total_cents([])==0\nassert total_cents([100,250,99])==449\nassert total_cents([100,-25])==75\n')
    e.save(oracle/'checks.json',{'checks':[check]})
    c={'schema_version':1,'task_id':'smoke','base_revision':base,'objective':'Fix total_cents in calculator.py to return the exact sum of integer cent amounts including empty lists and refunds. Preserve the public signature.','scope_in':['calculator.py'],'scope_out':['.devstack','.agents','AGENTS.md'],'risk':'low','acceptance':[{'id':'correct-total','observable':'Exact sum including empty list and negative amounts','oracle_id':'totals','required':True}],'allowed_capabilities':['read','write','check'],'budgets':{'wall_seconds':600,'max_nodes':8,'max_attempts':2,'max_concurrent':1},'oracle_digest':e.oracle_config(oracle)[1]}
    e.save(dest/'task.json',c); e.save(dest/'graph.json',e.plan(c,'bug'))
    ev=e.evidence(repo,c,base,oracle,e.timestamp()+30); e.require(ev['status']=='FAIL','smoke baseline must fail the oracle; observed '+ev['status'])
    cmd=[sys.executable,str(repo/'.devstack/autonomous.py' if portable else ROOT/'kit/autonomous.py'),'--repo',str(repo),'--contract',str(dest/'task.json'),'--oracle',str(oracle),'--run',str(dest/'run'),'--max-calls','4','--call-timeout','240','--authorize']
    result={'status':'READY','baseline_oracle':ev['status'],'repository':str(repo),'contract':str(dest/'task.json'),'oracle':str(oracle),'base_revision':base,'live_command':shlex.join(cmd),'note':'Live command consumes model usage and requires authenticated Codex CLI. No model was called by preparation.'}
    e.save(dest/'smoke.json',result); return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('destination',type=pathlib.Path); ap.add_argument('--plain',action='store_true',help='omit installed harness for matched headless benchmark'); ap.add_argument('--isolated-linux',action='store_true',help='run the calculator behind a Linux bubblewrap boundary'); a=ap.parse_args()
    try: print(json.dumps(prepare(a.destination,not a.plain,a.isolated_linux),indent=2))
    except (ValueError,OSError,subprocess.SubprocessError) as exc: print(json.dumps({'status':'BLOCKED','reason':str(exc)})); sys.exit(2)
