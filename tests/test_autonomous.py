import json, pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'kit'))
import engine as e

# Test double exercises the subprocess boundary, not actual model behavior.
FAKE=r'''#!/usr/bin/env python3
import json, pathlib, sys, os, time
args=sys.argv[1:]; prompt=args[-1]; cwd=pathlib.Path.cwd(); mode=args[args.index('--sandbox')+1]
assert args[0]=='exec' and '--json' in args and os.environ['DEVSTACK_CHILD']=='1'
scenario=(cwd/'scenario').read_text()
if mode=='read-only':
    assert 'DEVSTACK REVIEWER' in prompt
    out=pathlib.Path(args[args.index('--output-last-message')+1]); assert pathlib.Path(args[args.index('--output-schema')+1]).is_file()
    if scenario=='review_mutation': (cwd/'a.py').write_text('tampered')
    if scenario=='bad_review': out.write_text('not json'); sys.exit(0)
    failed=scenario=='review_fail' and (cwd/'a.py').read_text()!='value=2\n'
    out.write_text(json.dumps({'verdict':'FAIL' if failed else 'PASS','findings':['value incorrect'] if failed else []})); sys.exit(0)
assert mode=='workspace-write' and 'DEVSTACK WORKER' in prompt
spec=json.loads(prompt.split('\n',1)[1])
if scenario=='timeout': time.sleep(5)
if scenario=='exit': sys.exit(9)
if scenario=='auth_rejected':
    print(json.dumps({'type':'turn.failed','error':{'message':'HTTP 401 Unauthorized sensitive response'}}))
    sys.exit(1)
if scenario=='outside': (cwd/'protected.py').write_text('bad')
if scenario=='commit':
    import subprocess
    (cwd/'a.py').write_text('value=2\n'); subprocess.run(['git','add','a.py'],check=True); subprocess.run(['git','-c','user.name=Fake','-c','user.email=fake@localhost','commit','-m','bad'],check=True)
for p in spec['write_scope']:
    if p.endswith('.py'):
        n=1 if scenario=='always_fail' or (scenario in ('repair','review_fail') and spec['prior_failure_evidence'] is None) else 2
        (cwd/p).write_text(f'value={n}\n')
'''
class Autonomous(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.d=pathlib.Path(self.tmp.name).resolve(); self.repo=self.d/'repo'; self.repo.mkdir(); self.oracle=self.d/'oracle'; self.oracle.mkdir(); self.run_dir=self.d/'run'; self.contract=self.d/'contract.json'; self.fake=self.d/'fake-codex'; self.fake.write_text(FAKE); self.fake.chmod(0o700)
        e.git(self.repo,'init','-q'); e.git(self.repo,'config','user.name','Test'); e.git(self.repo,'config','user.email','test@localhost')
        for f in ('a.py','b.py','protected.py'): (self.repo/f).write_text('value=1\n')
        (self.repo/'scenario').write_text('pass'); self.save_base()
        (self.oracle/'checks.json').write_text(json.dumps({'checks':[{'id':'accept','argv':['{python}','{oracle}/accept.py'],'timeout_seconds':5}]})); (self.oracle/'accept.py').write_text('from pathlib import Path\nassert all(Path(p).read_text()=="value=2\\n" for p in ("a.py","b.py"))\n')
        self.c={'schema_version':1,'task_id':'auto','base_revision':self.base,'objective':'set both values to two','scope_in':['a.py','b.py'],'scope_out':['protected.py','scenario'],'risk':'medium','acceptance':[{'id':'both','observable':'both values equal two','oracle_id':'accept','required':True}],'allowed_capabilities':['read','write','check'],'budgets':{'wall_seconds':60,'max_nodes':8,'max_attempts':3,'max_concurrent':1},'oracle_digest':e.oracle_config(self.oracle)[1]}
    def save_base(self):
        e.git(self.repo,'add','.'); e.git(self.repo,'commit','-qm','base'); self.base=e.head(self.repo)
    def scenario(self,s):
        (self.repo/'scenario').write_text(s); self.save_base(); self.c['base_revision']=self.base
    def tearDown(self): self.tmp.cleanup()
    def invoke(self,*extra,expect=0,authorize=True):
        self.contract.write_text(json.dumps(self.c)); args=[sys.executable,str(ROOT/'kit/autonomous.py'),'--repo',str(self.repo),'--oracle',str(self.oracle),'--contract',str(self.contract),'--run',str(self.run_dir),'--codex',str(self.fake),'--max-calls','8','--call-timeout','4']
        if authorize: args+=['--authorize']
        result=subprocess.run(args+list(map(str,extra)),capture_output=True,text=True,timeout=70); self.assertEqual(result.returncode,expect,result.stdout+result.stderr); return json.loads(result.stdout)
    def test_end_to_end(self):
        out=self.invoke(); self.assertEqual(out['status'],'VERIFIED'); self.assertEqual(out['calls'],2); self.assertEqual(e.head(self.repo),self.base); self.assertEqual((self.repo/'a.py').read_text(),'value=1\n'); self.assertEqual((self.run_dir/'candidate/a.py').read_text(),'value=2\n'); self.assertEqual(out['candidate'],e.head(self.run_dir/'candidate')); self.assertEqual(json.loads((self.run_dir/'report.json').read_text()),out)
    def test_repair(self): self.scenario('repair'); out=self.invoke(); self.assertEqual(out['calls'],4); self.assertEqual(out['status'],'VERIFIED')
    def test_review_repair(self): self.scenario('review_fail'); out=self.invoke(); self.assertEqual(out['calls'],4); self.assertEqual([x['verdict'] for x in out['events'] if x['event']=='review'],['FAIL','PASS'])
    def test_repeated_failure(self): self.scenario('always_fail'); out=self.invoke(expect=1); self.assertEqual(out['status'],'FAILED'); self.assertIn('repeated',out['reason']); self.assertEqual(out['calls'],4)
    def test_high_risk(self): self.c['risk']='high'; self.assertEqual(self.invoke(expect=1)['status'],'NEEDS_APPROVAL')
    def test_parallel(self):
        plan=self.d/'workers.json'; plan.write_text(json.dumps({'workers':[{'id':'a','instruction':'a','write_scope':['a.py']},{'id':'b','instruction':'b','write_scope':['b.py']}]})); out=self.invoke('--workers',plan); self.assertEqual(out['calls'],3); self.assertTrue((self.run_dir/'worker-a').exists())
    def test_parallel_scope(self):
        plan=self.d/'workers.json'; plan.write_text(json.dumps({'workers':[{'id':'a','instruction':'a','write_scope':['a.py']},{'id':'b','instruction':'b','write_scope':['a.py']}]})); self.assertIn('overlapping',self.invoke('--workers',plan,expect=2)['reason']); self.assertFalse(self.run_dir.exists())
    def test_unauthorized_edit(self): self.scenario('outside'); self.assertIn('unauthorized path',self.invoke(expect=1)['reason']); self.assertEqual(e.head(self.repo),self.base)
    def test_unexpected_commit(self): self.scenario('commit'); self.assertIn('changed HEAD',self.invoke(expect=1)['reason'])
    def test_bad_review(self):
        self.scenario('bad_review')
        result=self.invoke(expect=1)
        self.assertEqual(result['status'],'BLOCKED')
        calls=[ev['label'] for ev in result['events'] if ev['event']=='call-end']
        self.assertEqual(calls,['build-1','review-1'])
    def test_review_mutation(self): self.scenario('review_mutation'); self.assertIn('review changed',self.invoke(expect=1)['reason'])
    def test_timeout(self): self.scenario('timeout'); self.assertIn('TIMEOUT',self.invoke('--call-timeout','1',expect=1)['reason'])
    def test_first_worker_auth_rejection_stops_siblings_and_review(self):
        self.scenario('auth_rejected')
        plan=self.d/'workers.json'
        plan.write_text(json.dumps({'workers':[{'id':'a','instruction':'a','write_scope':['a.py']},
                                              {'id':'b','instruction':'b','write_scope':['b.py']}]}))
        out=self.invoke('--workers',plan,expect=1)
        self.assertEqual(out['blocker'],'CLI_AUTH_REJECTED')
        self.assertEqual(out['calls'],1)
        self.assertNotIn('sensitive response',json.dumps(out))
    def test_exit(self): self.scenario('exit'); self.assertIn('FAIL',self.invoke(expect=1)['reason'])
    def test_budget(self): self.scenario('repair'); out=self.invoke('--max-calls','2',expect=1); self.assertEqual(out['calls'],2); self.assertIn('budget',out['reason'])
    def test_auth(self): self.assertIn('authorize',self.invoke(expect=2,authorize=False)['reason']); self.assertFalse(self.run_dir.exists())
    def test_oracle_mutation(self): (self.oracle/'accept.py').write_text('pass'); self.assertIn('digest mismatch',self.invoke(expect=2)['reason']); self.assertFalse(self.run_dir.exists())
    def test_source_dirty(self): (self.repo/'a.py').write_text('dirty'); self.assertIn('clean committed',self.invoke(expect=2)['reason'])
    def test_existing_run(self): self.run_dir.mkdir(); self.assertIn('new external',self.invoke(expect=2)['reason'])
    def test_no_cli(self): self.fake.unlink(); self.assertIn('CLI not found',self.invoke(expect=2)['reason'])
if __name__=='__main__': unittest.main()
