import importlib.util, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest
R=pathlib.Path(__file__).resolve().parent.parent

def load(name,path):
    s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
m=load('manager',R/'manage.py'); d=load('router',R/'kit/devstack.py'); e=load('compare',R/'evals/compare.py')

class Routing(unittest.TestCase):
    def test_tiny(self): self.assertEqual(d.route('tiny','low')['skills'],[])
    def test_high_risk_tiny(self): self.assertIn('release-decision',d.route('tiny','high')['skills'])
    def test_research_read_only(self): self.assertFalse(d.route('research','high',True,True)['write'])
    def test_parallel(self): self.assertIn('parallel-workstreams',d.route('feature','medium',parallel=True)['skills'])
    def test_uncertain(self): self.assertIn('verification-first',d.route('bug','low',uncertain=True)['skills'])
    def test_routing_names(self):
        for k in ('tiny','bug','feature','refactor','research','greenfield','optimization'):
            for risk in ('low','medium','high'):
                for n in d.route(k,risk,True,True)['skills']: self.assertTrue((m.SKILLS/n/'SKILL.md').exists())
    def test_manifest(self):
        p=json.loads((R/'plugins/devstack/plugin.json').read_text()); market=json.loads((R/'.agents/plugins/marketplace.json').read_text()); self.assertEqual(p['name'],market['plugins'][0]['name']); self.assertEqual((R/market['plugins'][0]['source']['path']).resolve(),m.SKILLS.parent)
    def test_skill_names(self):
        self.assertEqual(len(list(m.SKILLS.glob('*/SKILL.md'))),18)
        for f in m.SKILLS.glob('*/SKILL.md'): self.assertEqual(m.name_of(f),f.parent.name)

class Repo(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name); self.git('init','-q'); self.git('config','user.email','test@example.invalid'); self.git('config','user.name','Test'); (self.root/'base.txt').write_text('baseline'); self.git('add','.'); self.git('commit','-qm','base')
    def tearDown(self): self.tmp.cleanup()
    def git(self,*a): subprocess.run(['git',*a],cwd=self.root,check=True,capture_output=True)
    def cmd(self,*a): return subprocess.run([sys.executable,*map(str,a)],cwd=self.root,capture_output=True,text=True)
    def install(self,apply=True): return self.cmd(R/'manage.py','install',self.root,*(['--apply'] if apply else []))
    def verify(self): return self.cmd(self.root/'.devstack/devstack.py','verify')
    def setup_checks(self,argv,timeout=30):
        self.assertEqual(self.install().returncode,0); (self.root/'.devstack/checks.json').write_text(json.dumps({'checks':[{'id':'test','argv':argv,'timeout_seconds':timeout}]})); self.git('add','.'); self.git('commit','-qm','configure')
    def test_dry_run(self): self.assertEqual(self.install(False).returncode,0); self.assertFalse((self.root/'.agents').exists())
    def test_install_and_repeat(self):
        self.assertEqual(self.install().returncode,0); self.assertIn('0 additions',self.install().stdout)
        for f in m.files(m.SKILLS): self.assertEqual(f.read_bytes(),(self.root/'.agents/skills'/f.relative_to(m.SKILLS)).read_bytes())
    def test_installed_driver_help_keeps_committed_project_clean(self):
        self.assertEqual(self.install().returncode,0)
        self.git('add','.')
        self.git('commit','-qm','Install portable Devstack')
        env=os.environ.copy()
        env.pop('PYTHONDONTWRITEBYTECODE', None)
        result=subprocess.run([sys.executable,str(self.root/'.devstack/autonomous.py'),'--help'],
                              cwd=self.root,env=env,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        status=subprocess.check_output(['git','status','--porcelain','--untracked-files=all'],cwd=self.root)
        self.assertEqual(status,b'')
    def test_install_preserves_executable_skill_asset_and_detects_mode_drift(self):
        canonical=self.root/'canonical'
        skill=canonical/'custom'
        skill.mkdir(parents=True)
        (skill/'SKILL.md').write_text('---\nname: custom\ndescription: Test skill\n---\n')
        script=skill/'check.sh'
        script.write_text('#!/bin/sh\nexit 0\n')
        script.chmod(0o755)
        old=m.SKILLS
        m.SKILLS=canonical
        try:
            m.install(self.root,True)
            installed=self.root/'.agents/skills/custom/check.sh'
            self.assertTrue(m.executable(installed))
            installed.chmod(0o644)
            with self.assertRaisesRegex(ValueError,'conflict'):
                m.install(self.root,True)
        finally:
            m.SKILLS=old
    def test_conflict_preflight(self):
        f=self.root/'.devstack/devstack.py'; f.parent.mkdir(); f.write_text('custom'); self.assertNotEqual(self.install().returncode,0); self.assertFalse((self.root/'.agents').exists()); self.assertEqual(f.read_text(),'custom')
    def test_symlink(self):
        (self.root/'.agents').symlink_to(self.root/'base.txt'); self.assertNotEqual(self.install().returncode,0)
    def test_missing_checks(self): self.assertEqual(self.install().returncode,0); self.assertEqual(self.verify().returncode,2)
    def test_pass(self):
        self.setup_checks([sys.executable,'-c','print("ok")']); p=self.verify(); self.assertEqual(p.returncode,0,p.stderr); self.assertEqual(json.loads(p.stdout)['status'],'CHECKS_PASSED')
    def test_failure(self):
        self.setup_checks([sys.executable,'-c','raise SystemExit(3)']); p=self.verify(); self.assertEqual(p.returncode,1); self.assertEqual(json.loads(p.stdout)['checks'][0]['exit_code'],3)
    def test_mutation(self):
        self.setup_checks([sys.executable,'-c','open("base.txt","w").write("changed")']); p=self.verify(); self.assertEqual(p.returncode,1); self.assertFalse(json.loads(p.stdout)['tracked_state_unchanged'])
    def test_invalid_config(self):
        self.setup_checks([sys.executable,'-c','pass']); (self.root/'.devstack/checks.json').write_text('{"checks":[]}'); self.assertEqual(self.verify().returncode,2)
    def test_timeout(self):
        self.setup_checks([sys.executable,'-c','import time; time.sleep(5)'],1); p=self.verify(); self.assertEqual(p.returncode,1); self.assertEqual(json.loads(p.stdout)['checks'][0]['status'],'TIMEOUT')
    def test_import_preview_and_duplicate(self):
        with tempfile.TemporaryDirectory() as t:
            src=pathlib.Path(t)/'custom'; src.mkdir(); (src/'SKILL.md').write_text('---\nname: custom-test\ndescription: A test skill\n---\nContent'); old=m.SKILLS; m.SKILLS=self.root/'canonical'; m.SKILLS.mkdir()
            try:
                m.import_skill(src,False); self.assertFalse((m.SKILLS/'custom-test').exists()); m.import_skill(src,True); self.assertTrue((m.SKILLS/'custom-test/SKILL.md').exists()); self.assertRaises(ValueError,m.import_skill,src,True)
            finally: m.SKILLS=old

class Eval(unittest.TestCase):
    def rows(self):
        base={'task':'a','trial':1,'model':'same','base_revision':'abc','budget':100,'oracle_version':'1'}; return [dict(base,arm='baseline',accepted=False),dict(base,arm='devstack',accepted=True)]
    def test_pair(self): self.assertEqual(e.compare(self.rows())['wins'],1)
    def test_mismatch(self):
        rows=self.rows(); rows[1]['model']='different'; self.assertRaises(ValueError,e.compare,rows)
    def test_infrastructure_block_cannot_be_counted_as_rejection(self):
        rows=self.rows()
        rows[0]['status']='BLOCKED'
        with self.assertRaisesRegex(ValueError,'incomplete trial'):
            e.compare(rows)
    def test_missing(self): self.assertRaises(ValueError,e.compare,self.rows()[:1])
if __name__=='__main__': unittest.main()
