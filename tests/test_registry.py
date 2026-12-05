import pathlib, shutil, tempfile, unittest, sys
from unittest.mock import patch
R=pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R)); import registry
class Registry(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name); self.src=self.root/'source'; self.src.mkdir(); (self.src/'SKILL.md').write_text('---\nname: sample\ndescription: Sample skill\n---\nTest\n'); self.skills=self.root/'skills'; self.skills.mkdir(); self.q=self.root/'quarantine'
    def tearDown(self): self.tmp.cleanup()
    def test_stage_and_promote(self):
        info=registry.stage(self.src,self.q,False); self.assertFalse(self.q.exists()); self.assertFalse(self.skills.joinpath('sample').exists()); info=registry.stage(self.src,self.q,True); p=pathlib.Path(info['staged_path']); self.assertTrue(p.is_dir()); self.assertFalse(self.skills.joinpath('sample').exists()); registry.promote(p,self.skills,info['digest'],True); self.assertEqual(registry.inventory(self.skills)[0]['digest'],info['digest']); self.assertRaises(ValueError,registry.promote,p,self.skills,info['digest'],True)
    def test_modified_after_review(self):
        info=registry.inventory_skill(self.src); (self.src/'script.py').write_text('raise Exception("not executed")'); self.assertRaises(ValueError,registry.promote,self.src,self.skills,info['digest'],True); self.assertEqual(list(self.skills.iterdir()),[])
    def test_symlink(self):
        (self.src/'link').symlink_to(self.src/'SKILL.md'); self.assertRaises(ValueError,registry.inventory_skill,self.src)
    def test_script_not_executed(self):
        (self.src/'script.py').write_text('raise Exception("not executed")'); info=registry.stage(self.src,self.q,True); registry.promote(pathlib.Path(info['staged_path']),self.skills,info['digest'],True); self.assertTrue((self.skills/'sample/script.py').exists())
    def test_changed_source_cannot_leave_visible_staged_content(self):
        copy=shutil.copytree
        def change(src,dst,**kwargs):
            (src/'SKILL.md').write_text((src/'SKILL.md').read_text()+'changed')
            return copy(src,dst,**kwargs)
        with patch.object(registry.shutil,'copytree',side_effect=change):
            with self.assertRaisesRegex(ValueError,'source changed'):
                registry.stage(self.src,self.q,True)
        self.assertEqual(list((self.q/'sample').iterdir()),[])
    def test_stage_accepts_system_symlink_in_quarantine_ancestor(self):
        actual=self.root/'actual'
        actual.mkdir()
        alias=self.root/'alias'
        alias.symlink_to(actual,target_is_directory=True)
        info=registry.stage(self.src,alias/'quarantine',True)
        self.assertEqual(pathlib.Path(info['staged_path']).parents[1],actual.resolve()/'quarantine')
        with self.assertRaisesRegex(ValueError,'root must not be a symlink'):
            registry.stage(self.src,alias,True)
