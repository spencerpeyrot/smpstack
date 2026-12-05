import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'kit'))
import engine as e
class Parallel(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.d=pathlib.Path(self.t.name); self.r=self.d/'repo'; self.r.mkdir(); self.state=self.d/'run.json'; self.batch=self.d/'batch'; self.plan=self.d/'plan.json'; self.oracle=self.d/'oracle'; self.oracle.mkdir()
        self.git(self.r,'init','-q'); self.git(self.r,'config','user.name','Test'); self.git(self.r,'config','user.email','test@example.invalid')
        for p in ('a.py','b.py','protected.py'): (self.r/p).write_text('value=1\n')
        self.git(self.r,'add','.'); self.git(self.r,'commit','-qm','base'); self.base=e.head(self.r)
        (self.oracle/'checks.json').write_text(json.dumps({'checks':[{'id':'accept','argv':['{python}','{oracle}/test.py'],'timeout_seconds':5}]})); (self.oracle/'test.py').write_text('from pathlib import Path\nassert all(Path(p).read_text()=="value=2\\n" for p in ("a.py","b.py"))\n')
        self.c={'schema_version':1,'task_id':'parallel','base_revision':self.base,'objective':'change two modules','scope_in':['a.py','b.py'],'scope_out':['protected.py'],'risk':'medium','acceptance':[{'id':'both','observable':'both values are 2','oracle_id':'accept','required':True}],'allowed_capabilities':['read','write','check'],'budgets':{'wall_seconds':90,'max_nodes':8,'max_attempts':2,'max_concurrent':1},'oracle_digest':e.oracle_config(self.oracle)[1]}
        g=e.plan(self.c,'tiny'); cf=self.d/'contract.json'; gf=self.d/'graph.json'; cf.write_text(json.dumps(self.c)); gf.write_text(json.dumps(g)); self.engine('init',cf,gf); self.lease=self.engine('start','build')['active']['lease']; self.p={'workers':[{'id':'a','instruction':'modify a','write_scope':['a.py']},{'id':'b','instruction':'modify b','write_scope':['b.py']}]}; self.plan.write_text(json.dumps(self.p))
    def tearDown(self): self.t.cleanup()
    def git(self,r,*args): return subprocess.run(['git',*args],cwd=r,check=True,capture_output=True)
    def invoke(self,script,cmd,args,expect):
        p=subprocess.run([sys.executable,str(ROOT/'kit'/script),cmd,'--repo',str(self.r),'--state',str(self.state),*map(str,args)],capture_output=True,text=True,timeout=20); self.assertEqual(p.returncode,expect,p.stdout+p.stderr); return json.loads(p.stdout)
    def engine(self,cmd,*args,expect=0): return self.invoke('engine.py',cmd,args,expect)
    def par(self,cmd,*args,expect=0,lease=None): return self.invoke('parallel.py',cmd,['--batch',self.batch,'--lease',lease or self.lease,*args],expect)
    def init(self): return self.par('init',self.plan)
    def edit(self,i,filename=None):
        p=self.batch/i; (p/(filename or i+'.py')).write_text('value=2\n'); self.git(p,'add','.'); self.git(p,'commit','-qm','worker'); return e.head(p)
    def both(self):
        self.init()
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=2) as pool: revisions=list(pool.map(self.edit, ('a','b')))
        for i,rev in zip(('a','b'),revisions): self.par('collect',i,rev)
    def test_end_to_end(self):
        self.both(); result=self.par('integrate'); rev=result['integrated_revision']; self.assertEqual(e.head(self.r),self.base); self.assertEqual(result['status'],'INTEGRATED_UNVERIFIED'); self.assertEqual(self.par('integrate')['integrated_revision'],rev)
        self.git(self.r,'merge','--ff-only',rev); self.engine('complete','build','--lease',self.lease,'--summary','integrated'); review=self.engine('start','review')['active']['lease']; self.engine('complete','review','--lease',review,'--summary','manual review fixture'); self.assertEqual(self.engine('verify','verify','--candidate',rev,'--oracle',self.oracle)['status'],'VERIFIED')
    def test_worker_batch_can_resume_legacy_checkpoint(self):
        doc=e.load(self.state)
        legacy={'schema_version':1,'contract':doc['contract'],'graph':doc['graph'],'events':[]}
        snapshot=e.tree_snapshot(self.r,1)
        e.append(legacy,'init',{'snapshot':snapshot})
        e.append(legacy,'start',{'node':'build','lease':self.lease,'snapshot':snapshot})
        e.save(self.state,legacy)
        self.both()
        self.assertEqual(self.par('integrate')['status'],'INTEGRATED_UNVERIFIED')
    def test_worker_batch_accepts_an_alias_for_its_parent(self):
        alias=self.d/'alias'
        actual=self.d/'actual'
        actual.mkdir()
        alias.symlink_to(actual,target_is_directory=True)
        self.batch=alias/'batch'
        self.both()
        self.assertEqual(self.par('integrate')['status'],'INTEGRATED_UNVERIFIED')
        self.assertTrue((actual/'batch'/'batch.json').is_file())
    def test_batch_cannot_use_a_symlink_as_its_root(self):
        self.batch.symlink_to(self.r,target_is_directory=True)
        self.par('init',self.plan,expect=2)
    def test_overlap(self): self.p['workers'][1]['write_scope']=['a.py']; self.plan.write_text(json.dumps(self.p)); self.par('init',self.plan,expect=2)
    def test_outside_scope(self): self.p['workers'][1]['write_scope']=['protected.py']; self.plan.write_text(json.dumps(self.p)); self.par('init',self.plan,expect=2)
    def test_wrong_lease(self): self.par('init',self.plan,lease='wrong',expect=2)
    def test_worker_scope_violation(self): self.init(); self.par('collect','a',self.edit('a','b.py'),expect=2)
    def test_dirty_worker(self): self.init(); rev=self.edit('a'); (self.batch/'a'/'new').write_text('dirty'); self.par('collect','a',rev,expect=2)
    def test_incomplete_batch(self): self.init(); self.par('collect','a',self.edit('a')); self.par('integrate',expect=2)
    def test_parent_changed(self): self.both(); (self.r/'a.py').write_text('unrelated'); self.par('integrate',expect=2); self.assertEqual((self.r/'a.py').read_text(),'unrelated')
    def test_worker_changed_after_collection(self): self.both(); (self.batch/'a'/'a.py').write_text('unrelated'); self.par('integrate',expect=2)
    def test_duplicate_submission(self): self.init(); rev=self.edit('a'); self.par('collect','a',rev); self.par('collect','a',rev,expect=2)
    def test_resume_init(self): self.init(); self.assertEqual(self.init()['status'],'OPEN')
    def test_stale_parent_lease(self): self.init(); self.engine('recover','build','--lease',self.lease,'--reason','worker stopped','--worker-stopped'); self.par('status',expect=2)
if __name__=='__main__': unittest.main()
