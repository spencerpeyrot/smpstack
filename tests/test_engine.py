import copy, importlib.util, json, pathlib, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('engine',ROOT/'kit/engine.py'); e=importlib.util.module_from_spec(spec); spec.loader.exec_module(e)

class Engine(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.d=pathlib.Path(self.t.name); self.repo=self.d/'repo'; self.repo.mkdir(); self.oracle=self.d/'oracle'; self.oracle.mkdir(); self.state=self.d/'run.json'; self.cfile=self.d/'contract.json'; self.gfile=self.d/'graph.json'
        self.git('init','-q'); self.git('config','user.email','test@example.invalid'); self.git('config','user.name','Test'); (self.repo/'app.py').write_text('value = 1\n'); self.git('add','.'); self.git('commit','-qm','base'); self.base=e.head(self.repo)
        self.oracle_setup('from pathlib import Path\nassert Path("app.py").read_text() == "value = 2\\n"\n')
        self.c={'schema_version':1,'task_id':'task','base_revision':self.base,'objective':'Change value to 2','scope_in':['app.py'],'scope_out':[],'risk':'medium','acceptance':[{'id':'value','observable':'value is 2','oracle_id':'test','required':True}],'allowed_capabilities':['read','write','check'],'budgets':{'wall_seconds':90,'max_nodes':8,'max_attempts':2,'max_concurrent':1},'oracle_digest':e.oracle_config(self.oracle)[1]}
        self.g={'schema_version':1,'task_id':'task','contract_digest':e.digest(self.c),'nodes':[self.node('build','implement',[],['app.py']),self.node('verify','verify',['build'],[])]}
    def tearDown(self): self.t.cleanup()
    def git(self,*a): return subprocess.run(['git',*a],cwd=self.repo,check=True,capture_output=True)
    def oracle_setup(self,code,timeout=10):
        (self.oracle/'test.py').write_text(code); (self.oracle/'checks.json').write_text(json.dumps({'checks':[{'id':'test','argv':['{python}','{oracle}/test.py'],'timeout_seconds':timeout}]}))
    def node(self,id,primitive,deps,scope,required=True): return {'id':id,'primitive_id':primitive,'depends_on':deps,'inputs':{'instruction':'work'},'write_scope':scope,'required':required}
    def cmd(self,name,*args,expect=0):
        p=subprocess.run([sys.executable,str(ROOT/'kit/engine.py'),name,'--repo',str(self.repo),'--state',str(self.state),*map(str,args)],capture_output=True,text=True,timeout=30); self.assertEqual(p.returncode,expect,p.stdout+p.stderr); return json.loads(p.stdout)
    def init(self):
        self.g['contract_digest']=e.digest(self.c); self.cfile.write_text(json.dumps(self.c)); self.gfile.write_text(json.dumps(self.g)); return self.cmd('init',self.cfile,self.gfile)
    def build(self,value=2):
        lease=self.cmd('start','build')['active']['lease']; (self.repo/'app.py').write_text(f'value = {value}\n'); self.git('add','.'); self.git('commit','-qm','candidate'); self.cmd('complete','build','--lease',lease,'--summary','changed'); return e.head(self.repo)
    def verify(self,rev,expect=0): return self.cmd('verify','verify','--candidate',rev,'--oracle',self.oracle,expect=expect)
    def test_happy_path(self):
        self.init(); rev=self.build(); out=self.verify(rev); self.assertEqual(out['status'],'VERIFIED'); self.assertEqual(out['evidence']['candidate'],rev); self.assertEqual(out['evidence']['checks'][0]['status'],'PASS'); self.assertEqual(self.cmd('status')['status'],'VERIFIED'); self.cmd('start','build',expect=2)
    def test_failed_oracle(self): self.init(); out=self.verify(self.build(3),1); self.assertEqual(out['status'],'FAILED')
    def test_changed_oracle(self): self.init(); rev=self.build(); self.oracle_setup('pass'); out=self.verify(rev,1); self.assertEqual(out['status'],'BLOCKED'); self.assertIn('digest mismatch',out['evidence']['reason'])
    def test_high_risk(self): self.c['risk']='high'; self.init(); self.assertEqual(self.verify(self.build(),1)['status'],'NEEDS_APPROVAL')
    def test_read_mutation(self):
        self.g['nodes'].insert(0,self.node('read','discover',[],[])); self.g['nodes'][1]['depends_on']=['read']; self.init(); lease=self.cmd('start','read')['active']['lease']; (self.repo/'app.py').write_text('oops'); self.cmd('complete','read','--lease',lease,'--summary','read',expect=2); self.assertEqual(self.cmd('status')['active']['lease'],lease)
    def test_recovery_and_retries(self):
        self.init(); lease=self.cmd('start','build')['active']['lease']; self.cmd('recover','build','--lease',lease,'--reason','interruption',expect=2); self.cmd('recover','build','--lease',lease,'--reason','worker stopped','--worker-stopped'); lease2=self.cmd('start','build')['active']['lease']; self.assertNotEqual(lease,lease2); self.cmd('complete','build','--lease',lease,'--summary','old',expect=2); out=self.cmd('fail','build','--lease',lease2,'--reason','new evidence',expect=1); self.assertEqual(out['status'],'FAILED')
    def test_checkpoint_mismatch(self): self.init(); (self.repo/'new').write_text('x'); self.assertFalse(self.cmd('status')['checkpoint_matches']); self.cmd('start','build',expect=2)
    def test_untracked_content_snapshot(self):
        p=self.repo/'new'; p.write_text('a'); a=e.tree_snapshot(self.repo); p.write_text('b'); self.assertNotEqual(a,e.tree_snapshot(self.repo))
    def test_outside_candidate_scope(self):
        self.init(); lease=self.cmd('start','build')['active']['lease']; (self.repo/'other').write_text('x'); self.git('add','.'); self.git('commit','-qm','outside'); self.cmd('complete','build','--lease',lease,'--summary','claimed'); self.assertEqual(self.verify(e.head(self.repo),1)['status'],'BLOCKED')
    def test_no_fake_verification(self): self.init(); self.build(); self.cmd('start','verify',expect=2); self.cmd('complete','verify','--lease','fake','--summary','passed',expect=2)
    def test_dirty_candidate(self):
        self.init(); lease=self.cmd('start','build')['active']['lease']; (self.repo/'app.py').write_text('value = 2\n'); self.cmd('complete','build','--lease',lease,'--summary','dirty'); self.assertEqual(self.verify(self.base,1)['status'],'BLOCKED')
    def test_corrupt_checkpoint(self):
        self.init(); doc=json.loads(self.state.read_text()); doc['events'][0]['data']['snapshot']='tampered'; self.state.write_text(json.dumps(doc)); self.cmd('status',expect=2)
    def test_candidate_mutation(self):
        self.oracle_setup('from pathlib import Path\nPath("app.py").write_text("oops")\n'); self.c['oracle_digest']=e.oracle_config(self.oracle)[1]; self.init(); out=self.verify(self.build(),1); self.assertEqual(out['evidence']['checks'][0]['status'],'INFRA_ERROR'); self.assertEqual((self.repo/'app.py').read_text(),'value = 2\n')
    def test_timeout(self):
        self.oracle_setup('import time\ntime.sleep(9)\n',1); self.c['oracle_digest']=e.oracle_config(self.oracle)[1]; self.init(); out=self.verify(self.build(),1); self.assertEqual(out['evidence']['checks'][0]['status'],'TIMEOUT')
    def test_missing_oracle(self):
        self.c['acceptance'][0]['oracle_id']='missing'; self.init(); out=self.verify(self.build(),1); self.assertEqual(out['status'],'BLOCKED')
    def test_lock(self):
        self.init()
        with e.lock(self.state): self.cmd('status',expect=2)
    def test_optional_skip(self):
        self.g['nodes'].insert(1,self.node('review','review',['build'],[],False)); self.g['nodes'][-1]['depends_on']=['review']; self.init(); rev=self.build(); self.cmd('skip','review','--reason','not needed'); self.assertEqual(self.verify(rev)['status'],'VERIFIED')
    def test_plan_adapts(self):
        g=e.plan(self.c,'refactor'); self.assertEqual([n['primitive_id'] for n in g['nodes']],['discover','design','implement','review','verify']); self.c['risk']='low'; self.assertEqual([n['primitive_id'] for n in e.plan(self.c,'tiny')['nodes']],['implement','verify'])
    def test_unauthorized_capability(self):
        self.c['allowed_capabilities']=['read','check']; self.g['contract_digest']=e.digest(self.c); self.assertRaises(e.Invalid,e.validate_graph,self.c,self.g)
    def test_cycle(self):
        self.g['nodes'][0]['depends_on']=['verify']; self.assertRaises(e.Invalid,e.validate_graph,self.c,self.g)
    def test_overlapping_writes(self):
        self.g['nodes'].insert(1,self.node('other','implement',[],['app.py'])); self.g['nodes'][-1]['depends_on'].append('other'); self.assertRaises(e.Invalid,e.validate_graph,self.c,self.g)
    def test_unknown_primitive(self): self.g['nodes'][0]['primitive_id']='shell'; self.assertRaises(e.Invalid,e.validate_graph,self.c,self.g)
    def test_unapproved_scope(self): self.g['nodes'][0]['write_scope']=['secret']; self.assertRaises(e.Invalid,e.validate_graph,self.c,self.g)
    def test_missing_final_verifier(self): self.g['nodes'].pop(); self.assertRaises(e.Invalid,e.validate_graph,self.c,self.g)
    def test_budget(self): self.c['budgets']['max_nodes']=1; self.g['contract_digest']=e.digest(self.c); self.assertRaises(e.Invalid,e.validate_graph,self.c,self.g)
    def test_scope_out(self): self.c['scope_in']=['app.py']; self.c['scope_out']=['app.py']; self.g['contract_digest']=e.digest(self.c); self.assertRaises(e.Invalid,e.validate_graph,self.c,self.g)
    def test_stale_dependency(self): self.init(); self.cmd('verify','verify','--candidate',self.base,'--oracle',self.oracle,expect=2)
    def test_deadline(self):
        self.c['budgets']['wall_seconds']=1; self.init(); import time; time.sleep(1.1); self.cmd('start','build',expect=2)
    def test_verifier_path_not_repo(self): self.init(); rev=self.build(); self.cmd('verify','verify','--candidate',rev,'--oracle',self.repo,expect=1)

if __name__=='__main__': unittest.main()
