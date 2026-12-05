import json, pathlib, sys, tempfile, unittest, types, subprocess
ROOT=pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'kit')); sys.path.insert(0,str(ROOT/'evals'))
import engine as e, memory, acceptance, benchmark
from test_autonomous import FAKE

class Memory(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.p=pathlib.Path(self.t.name).resolve()/'store.json'; self.x={'project':'one','kind':'failure','title':'Use a regression check','observation':'Case failed in a controlled run.','applicability':'Calculator tasks only','revision':'a'*40,'evidence_digest':'b'*64,'tags':['python','test']}
    def tearDown(self): self.t.cleanup()
    def stage(self,x=None): return memory.change(self.p,'stage',record=x or self.x)
    def test_lifecycle(self):
        h=self.stage(); self.assertEqual(memory.retrieve(self.p,'one',['python']),[]); memory.change(self.p,'approve',digest=h); self.assertEqual(memory.retrieve(self.p,'one',['python'])[0]['digest'],h); memory.change(self.p,'retire',digest=h); self.assertEqual(memory.retrieve(self.p,'one',['python']),[]); self.assertRaises(ValueError,self.stage)
    def test_project_isolation(self):
        h=self.stage(); memory.change(self.p,'approve',digest=h); self.assertEqual(memory.retrieve(self.p,'other',['python']),[]); self.assertEqual(memory.retrieve(self.p,'one',['unrelated']),[])
    def test_tamper(self):
        h=self.stage(); x=e.load(self.p); x['pending'][h]['observation']='changed'; e.save(self.p,x); self.assertRaises(ValueError,memory.change,self.p,'approve',digest=h)
    def test_review_pin(self): self.stage(); self.assertRaises(ValueError,memory.change,self.p,'approve',digest='c'*64)
    def test_dedup(self):
        h=self.stage(); self.assertEqual(h,self.stage()); memory.change(self.p,'approve',digest=h); self.stage(); self.assertEqual(len(memory.read_store(self.p)['approved']),1); self.assertFalse(memory.read_store(self.p)['pending'])
    def test_invalid(self): self.assertRaises(ValueError,self.stage,dict(self.x,tags=['x','x']))
    def test_due_lesson_requires_recheck_before_retrieval(self):
        stale=self.stage(dict(self.x,recheck_after='2000-01-01'))
        current=self.stage(dict(self.x,recheck_after='9999-01-01'))
        for digest in (stale,current):
            memory.change(self.p,'approve',digest=digest)
        self.assertEqual([r['digest'] for r in memory.retrieve(self.p,'one',['python'])],[current])
        self.assertIn(stale,memory.read_store(self.p)['approved'])
        with self.assertRaises(ValueError):
            self.stage(dict(self.x,recheck_after='2000-02-30'))
    def test_rank(self):
        for x in (self.x,dict(self.x,title='Other',tags=['python'])):
            h=self.stage(x); memory.change(self.p,'approve',digest=h)
        self.assertEqual(memory.retrieve(self.p,'one',['python','test'],1)[0]['lesson']['title'],self.x['title'])
    def test_symlink(self):
        d=self.p.parent/'else'; d.mkdir(); (self.p.parent/'alias').symlink_to(d,target_is_directory=True); self.assertRaises(ValueError,memory.change,self.p.parent/'alias'/'store.json','stage',record=self.x)
    def test_cli_requires_approval(self):
        h=self.stage(); r=subprocess.run([sys.executable,str(ROOT/'kit/memory.py'),'--store',str(self.p),'approve',h],capture_output=True); self.assertEqual(r.returncode,2); self.assertFalse(memory.read_store(self.p)['approved'])

class Fixture(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.d=pathlib.Path(self.t.name).resolve(); self.r=self.d/'repo'; self.r.mkdir(); self.o=self.d/'oracle'; self.o.mkdir(); self.cpath=self.d/'contract.json'; self.fake=self.d/'fake'; self.fake.write_text(FAKE.replace("assert mode=='workspace-write' and 'DEVSTACK WORKER' in prompt","assert mode=='workspace-write'").replace("spec=json.loads(prompt.split('\\n',1)[1])","spec=json.loads(prompt.split('\\n')[1]); spec.setdefault('prior_failure_evidence',None)")); self.fake.chmod(0o700)
        e.git(self.r,'init','-q'); e.git(self.r,'config','user.name','Test'); e.git(self.r,'config','user.email','test@example.invalid')
        for f in ('a.py','b.py','protected.py'): (self.r/f).write_text('value=1\n')
        (self.r/'scenario').write_text('pass'); self.base=self.commit()
        (self.o/'checks.json').write_text(json.dumps({'checks':[{'id':'accept','argv':['{python}','{oracle}/accept.py'],'timeout_seconds':5}]})); (self.o/'accept.py').write_text('from pathlib import Path\nassert all(Path(p).read_text()=="value=2\\n" for p in ("a.py","b.py"))\n')
        self.c={'schema_version':1,'task_id':'pilot','base_revision':self.base,'objective':'set both values to two','scope_in':['a.py','b.py'],'scope_out':['protected.py','scenario'],'risk':'medium','acceptance':[{'id':'both','observable':'both values equal two','oracle_id':'accept','required':True}],'allowed_capabilities':['read','write','check'],'budgets':{'wall_seconds':60,'max_nodes':8,'max_attempts':3,'max_concurrent':1},'oracle_digest':e.oracle_config(self.o)[1]}; e.save(self.cpath,self.c)
    def tearDown(self): self.t.cleanup()
    def commit(self): e.git(self.r,'add','.'); e.git(self.r,'commit','-qm','test'); return e.head(self.r)
    def fixed(self):
        for f in ('a.py','b.py'): (self.r/f).write_text('value=2\n')
        return self.commit()
    def gate(self,rev=None,h=None): return acceptance.evaluate(self.r,self.cpath,self.o,h or e.digest(self.c),rev or e.head(self.r))
    def pilot(self,**kw):
        a=dict(repo=self.r,contract=self.cpath,oracle=self.o,output=self.d/'results',model='fake-model',codex=str(self.fake),trials=1,seed=42,max_calls=6,call_timeout=5,authorize=True); a.update(kw); return benchmark.pilot(types.SimpleNamespace(**a))
    def test_gate_pass_and_fail(self):
        self.assertEqual(self.gate()['status'],'FAIL'); rev=self.fixed(); result=self.gate(); self.assertEqual(result['status'],'PASS'); self.assertEqual(result['candidate'],rev)
    def test_high_risk_passing_oracle_requires_approval_and_nonzero_exit(self):
        self.c['risk']='high'
        e.save(self.cpath,self.c)
        rev=self.fixed()
        result=subprocess.run([sys.executable,str(ROOT/'kit/acceptance.py'),
                               '--repo',str(self.r),'--contract',str(self.cpath),
                               '--oracle',str(self.o),'--contract-digest',e.digest(self.c),
                               '--revision',rev],capture_output=True,check=False)
        self.assertEqual(result.returncode,3,result.stdout)
        data=json.loads(result.stdout)
        self.assertEqual(data['status'],'NEEDS_APPROVAL')
        self.assertEqual(data['evidence']['status'],'PASS')
        self.assertTrue(data['approval_required'])
    def test_gate_blocks_a_change_to_the_original_checkout_during_verification(self):
        rev=self.fixed()
        with (self.o/'accept.py').open('a') as checker:
            checker.write(f'Path({str(self.r / "new-file")!r}).touch()\n')
        self.c['oracle_digest']=e.oracle_config(self.o)[1]
        e.save(self.cpath,self.c)
        result=self.gate(rev)
        self.assertEqual(result['status'],'BLOCKED')
        self.assertIn('checkout changed',result['evidence']['reason'])
    def test_gate_wrong_revision(self): self.fixed(); self.assertRaises(ValueError,self.gate,self.base)
    def test_gate_wrong_pin(self): self.assertRaises(ValueError,self.gate,h='a'*64)
    def test_gate_tampered_oracle(self): (self.o/'accept.py').write_text('pass'); self.assertEqual(self.gate()['status'],'BLOCKED')
    def test_gate_distinguishes_pinned_infrastructure_exit(self):
        config=e.load(self.o/'checks.json')
        config['checks'][0]['infra_exit_codes']=[125]
        e.save(self.o/'checks.json',config)
        (self.o/'accept.py').write_text('raise SystemExit(125)\n')
        self.c['oracle_digest']=e.oracle_config(self.o)[1]
        e.save(self.cpath,self.c)
        result=self.gate()
        self.assertEqual(result['status'],'BLOCKED')
        self.assertEqual(result['evidence']['checks'][0]['status'],'INFRA_ERROR')
    def test_gate_scope(self):
        (self.r/'protected.py').write_text('bad'); self.commit(); self.assertEqual(self.gate()['status'],'BLOCKED')
    def test_gate_candidate_contract(self):
        c=self.r/'contract.json'; e.save(c,self.c); self.assertRaises(ValueError,acceptance.evaluate,self.r,c,self.o,e.digest(self.c),self.base)
    def test_paired_pilot(self):
        result=self.pilot(trials=2); self.assertEqual(result['status'],'COMPLETE'); self.assertEqual(result['comparison']['pairs'],2); self.assertEqual(result['comparison']['baseline_acceptance'],1); self.assertEqual(result['comparison']['devstack_acceptance'],1); self.assertEqual(e.head(self.r),self.base); self.assertEqual({r['calls'] for r in result['rows']},{1,2}); self.assertTrue((self.d/'results/summary.json').exists())
    def test_oracle_score_separate_from_review(self):
        self.fake.write_text(self.fake.read_text().replace("failed=scenario=='review_fail' and (cwd/'a.py').read_text()!='value=2\\n'", "failed=True")); x=self.pilot(); self.assertEqual(x['status'],'COMPLETE'); row=next(r for r in x['rows'] if r['arm']=='devstack'); self.assertTrue(row['accepted']); self.assertFalse(row['release_ready'])
    def test_pilot_blocked_not_scored(self):
        self.fake.write_text('#!/usr/bin/env python3\nraise SystemExit(8)\n'); x=self.pilot(); self.assertEqual(x['status'],'INCOMPLETE'); self.assertNotIn('comparison',x); self.assertEqual([r['calls'] for r in x['rows']],[1,1]); self.assertTrue(all(r['accepted'] is None for r in x['rows']))
    def test_pilot_auth_rejection_records_all_arms_and_stops_requests(self):
        self.fake.write_text("""#!/usr/bin/env python3
import json
import sys
if sys.argv[1]=='login':
    print('Logged in using ChatGPT')
    sys.exit(0)
print(json.dumps({'type':'error','message':'401 Unauthorized'}))
sys.exit(1)
""")
        x=self.pilot(trials=2)
        self.assertEqual(x['status'],'INCOMPLETE')
        self.assertEqual([r['calls'] for r in x['rows']],[1,0,0,0])
        self.assertEqual({r['blocker'] for r in x['rows']},{'CLI_AUTH_REJECTED'})
        self.assertTrue(all(r['accepted'] is None for r in x['rows']))
    def test_pilot_requires_auth(self): self.assertRaises(ValueError,self.pilot,authorize=False); self.assertFalse((self.d/'results').exists())
    def test_pilot_rejects_passing_baseline(self): self.c['base_revision']=self.fixed(); e.save(self.cpath,self.c); self.assertRaises(ValueError,self.pilot)
    def test_pilot_rejects_tampered_oracle(self): (self.o/'accept.py').write_text('pass'); self.assertRaises(ValueError,self.pilot)
    def test_pilot_existing_output(self): (self.d/'results').mkdir(); self.assertRaises(ValueError,self.pilot)
    def test_pilot_rejects_installed_harness(self):
        (self.r/'.devstack').mkdir(); (self.r/'.devstack/x').write_text('x'); self.c['base_revision']=self.commit(); e.save(self.cpath,self.c); self.assertRaises(ValueError,self.pilot)
if __name__=='__main__': unittest.main()
