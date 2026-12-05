from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"evals"),str(ROOT/"kit")]
import compare
import engine
import mobile_pilot


class ScoreRules(unittest.TestCase):
    def setUp(self):
        self.base={"task":"fixture","trial":1,"model":"test","base_revision":"a",
                   "budget":{"wall_seconds":60},"oracle_version":"pin","accepted":True,
                   "effort":"medium","permissions":"offline","seconds":4,"oracle_status":"PASS"}

    def test_reject_contradictory_oracle_effort_and_budget(self):
        first=dict(self.base,arm="baseline")
        second=dict(self.base,arm="devstack")
        for mutation in ({"oracle_status":"FAIL"},{"effort":"high"},{"seconds":61},{"permissions":"online"}):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                compare.compare([first,dict(second,**mutation)])

    def test_eligibility_requires_observations_and_comparable_time(self):
        trial=dict(self.base,environment="test",wall_seconds=60)
        observed=dict(trial,task_session="thread-1",elapsed_seconds=40,
                      isolation_confirmed=True,treatment_confirmed=True)
        receipt={"bootstrap_seconds":39}
        self.assertIsNone(mobile_pilot.eligibility(observed,trial,receipt))
        self.assertIn("shorter",mobile_pilot.eligibility(dict(observed,elapsed_seconds=5),trial,receipt))
        self.assertIn("exceeded",mobile_pilot.eligibility(dict(observed,elapsed_seconds=66),trial,receipt))
        self.assertIn("model",mobile_pilot.eligibility(dict(observed,model=None),trial,receipt))
        self.assertFalse(mobile_pilot.measurement(10**400))


@unittest.skipUnless(sys.platform=="linux" and shutil.which("bwrap"),"Linux bubblewrap integration")
class MobileRoundTrip(unittest.TestCase):
    def test_packet_exports_exact_candidate_and_scores_only_external_oracles(self):
        if subprocess.run(["bwrap","--unshare-all","--ro-bind","/usr","/usr","--symlink","usr/lib","/lib",
                           "--symlink","usr/lib64","/lib64","--","/usr/bin/true"],
                          capture_output=True).returncode:
            self.skipTest("bubblewrap namespaces unavailable")
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            pilot=root/"pilot"
            source=root/"skill-source"
            shutil.copytree(ROOT/"plugins/devstack/skills",source/"plugins/devstack/skills")
            engine.git(source,"init","-q")
            engine.git(source,"add",".")
            engine.git(source,"-c","user.name=Fixture","-c","user.email=test@localhost","commit","-qm","skills")
            plan,pin=mobile_pilot.prepare(pilot,"test","model","medium",60,42,engine.head(source),
                                           skill_repo=source)
            incoming=root/"incoming"
            incoming.mkdir()
            observed={}
            for trial in plan["trials"]:
                tag=trial["packet_id"]
                extracted=root/tag
                with ZipFile(pilot/"packets"/f"{tag}.zip") as packet:
                    self.assertTrue(all(entry in {"source.bundle","packet.json","mobile_arm.py","PROMPT.md"}
                                        or entry.startswith("skills/") for entry in packet.namelist()))
                    self.assertEqual("skills/dev-mode/SKILL.md" in packet.namelist(),trial["arm"]=="smpstack")
                    packet.extractall(extracted)
                if trial["task"]!="help-copy":
                    continue
                run=root/f"{tag}-run"
                helper=[sys.executable,str(extracted/"mobile_arm.py")]
                subprocess.run([*helper,"start",str(run)],check=True,capture_output=True)
                repo=run/"checkout"
                (repo/"help.txt").write_text("Synchronize records\n\nUsage: sync --dry-run\n")
                engine.git(repo,"add","help.txt")
                engine.git(repo,"-c","user.name=Fixture","-c","user.email=test@localhost","commit","-qm","reference")
                subprocess.run([*helper,"finish",str(run)],check=True,capture_output=True)
                shutil.copyfile(run/f"{tag}-result.zip",incoming/f"{tag}-result.zip")
                observed[tag]={key:trial[key] for key in ("model","effort","environment","permissions")}
                observed[tag].update(task_session=tag,elapsed_seconds=20,isolation_confirmed=True,treatment_confirmed=True,
                                     archive_sha256=engine.filehash(incoming/f"{tag}-result.zip"))
            result=mobile_pilot.score(pilot/"verifier",incoming,observed,pin)
            self.assertEqual(result["comparable_pairs"],1)
            self.assertEqual(result["baseline_passes"],1)
            self.assertEqual(result["smpstack_passes"],1)
            self.assertEqual(sum(r["status"]=="MISSING" for r in result["arms"]),4)
            self.assertNotIn("validated performance",mobile_pilot.markdown(result))
            second=list(observed.values())[1]
            digest=second["archive_sha256"]
            second["archive_sha256"]="a"*64
            edited=mobile_pilot.score(pilot/"verifier",incoming,observed,pin)
            self.assertEqual(edited["comparable_pairs"],0)
            self.assertEqual(sum(r["status"]=="BLOCKED" for r in edited["arms"]),1)
            second["archive_sha256"]=digest
            second["task_session"]=list(observed.values())[0]["task_session"]
            reused=mobile_pilot.score(pilot/"verifier",incoming,observed,pin)
            self.assertEqual(reused["comparable_pairs"],0)
            self.assertEqual(sum(r["status"]=="INELIGIBLE" for r in reused["arms"]),2)
