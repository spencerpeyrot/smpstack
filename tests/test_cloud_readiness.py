import copy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "kit"), str(ROOT / "evals")]
import autonomous
import capabilities
import engine
import governed_gate
import native_benchmark
import policy_review


def contract(base, oracle):
    return {
        "schema_version": 1, "task_id": "trial", "base_revision": base, "objective": "set expected value",
        "scope_in": ["a.py"], "scope_out": [], "risk": "medium",
        "acceptance": [{"id": "observable", "observable": "expected", "oracle_id": "check", "required": True}],
        "allowed_capabilities": ["read", "write", "check"],
        "budgets": {"wall_seconds": 30, "max_nodes": 8, "max_attempts": 2, "max_concurrent": 1},
        "oracle_digest": oracle,
    }


class Adapters(unittest.TestCase):
    def test_child_cannot_inherit_ambient_git_tokens(self):
        with patch.dict(os.environ,{"GH_TOKEN":"test","GIT_CONFIG_COUNT":"test","SSH_AUTH_SOCK":"test"}):
            env=capabilities.child_environment()
        self.assertEqual(env["DEVSTACK_CHILD"],"1")
        self.assertFalse({"GH_TOKEN","GIT_CONFIG_COUNT","SSH_AUTH_SOCK"} & env.keys())

    def test_observed_tool_and_permission_routing(self):
        inputs = dict(tools={"spawn_agent", "wait_agent"}, delegated=True, scoped=True,
                      cli={"authentication":"SIGNED_IN_UNVERIFIED"},
                      headless_authorized=True, headless_turn="passed", write=True)
        self.assertEqual(capabilities.select(**inputs), "native")
        self.assertEqual(capabilities.select(**dict(inputs, scoped=False)), "headless")
        self.assertEqual(capabilities.select(**dict(inputs, scoped=False, headless_turn="unknown")), "portable")
        self.assertEqual(capabilities.select(**dict(inputs, write=False)), "inspect-only")

    def test_auth_rejection_is_classified_without_persisting_message(self):
        observer = capabilities.CodexEvents()
        observer.feed(b'{"type":"item.completed","item":{"text":"403 forbidden"}}\n')
        observer.feed(b'{"type":"turn.failed","error":{"message":"status 401')
        observer.feed(b' (sensitive response)"}}')
        result = observer.finish({"status":"FAIL"})
        self.assertEqual(result, {"status":"INFRA_ERROR", "blocker":"CLI_AUTH_REJECTED"})
        self.assertFalse(observer.pending)
        with self.assertRaises(capabilities.RuntimeBlocked):
            capabilities.require_process(result, "builder")

    def test_success_and_unrelated_failures_are_not_auth_rejections(self):
        for event, status in [(b'{"type":"error","message":"status 401"}\n', "PASS"),
                              (b'{"type":"item.completed","message":"status 401"}\n', "FAIL")]:
            observer = capabilities.CodexEvents()
            observer.feed(event)
            self.assertEqual(observer.finish({"status":status}), {"status":status})


class Verification(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        engine.git(self.repo, "init", "-q")
        (self.repo / "a.py").write_text("value=0\n")
        engine.git(self.repo, "add", ".")
        engine.git(self.repo, "-c", "user.name=Test", "-c", "user.email=test@localhost", "commit", "-qm", "baseline")
        self.rev = engine.head(self.repo)
        self.oracle = self.root / "oracle"
        self.oracle.mkdir()
        engine.save(self.oracle / "checks.json", {"checks": [
            {"id":"check","argv":["{python}","-c","raise SystemExit(1)"],"timeout_seconds":3}
        ]})
        self.contract = contract(self.rev, engine.oracle_config(self.oracle)[1])

    def test_mode_change_differs_under_current_snapshot_only(self):
        old, current = engine.tree_snapshot(self.repo,1), engine.tree_snapshot(self.repo)
        (self.repo / "a.py").chmod(0o755)
        self.assertEqual(engine.tree_snapshot(self.repo,1), old)
        self.assertNotEqual(engine.tree_snapshot(self.repo), current)

    def test_evidence_executes_checks_from_only_the_verified_copy(self):
        normal = engine.oracle_config

        def hostile_source(path):
            checks, digest = normal(path)
            if path == self.oracle:
                checks[0]["argv"] = ["{python}", "-c", "raise SystemExit(0)"]
            return checks, digest

        with patch.object(engine, "oracle_config", side_effect=hostile_source):
            result = engine.evidence(self.repo, self.contract, self.rev, self.oracle, engine.timestamp()+10)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["checks"][0]["exit_code"], 1)

    def test_materialization_obeys_expired_deadline(self):
        with self.assertRaisesRegex(ValueError,"deadline"):
            engine.materialize(self.repo,self.rev,self.root/"out",engine.timestamp()-1)

    def test_clone_does_not_transfer_unreachable_objects(self):
        other = self.root / "secret"
        other.write_text("unreachable data")
        oid = engine.git(self.repo,"hash-object","-w",str(other)).decode().strip()
        dest = self.root/"candidate"
        autonomous.clone(self.repo,dest,self.rev)
        with self.assertRaises(subprocess.CalledProcessError):
            engine.git(dest,"cat-file","-e",oid)

    def test_governed_gate_requires_independent_exact_review(self):
        pin = engine.digest(self.contract)
        report = {"candidate":self.rev,"contract_digest":pin,"status":"PASS",
                  "evidence":{"candidate":self.rev,"oracle_digest":self.contract["oracle_digest"],
                              "status":"PASS","checks":[{"id":"check","status":"PASS"}]}}
        review = {"reviewer":"verifier-id","revision":self.rev,"verdict":"APPROVED"}
        def check(r, owner=review):
            return governed_gate.decision(self.contract,pin,self.rev,r,owner,{"verifier-id"})["state"]
        self.assertEqual(check(report), "success")
        self.assertEqual(check(report,None), "pending")
        with self.assertRaisesRegex(ValueError,"stale"):
            check(report,dict(review,revision="b"*40))
        with self.assertRaisesRegex(ValueError,"unauthorized"):
            check(report,dict(review,reviewer="candidate-agent"))
        missing = copy.deepcopy(report)
        missing["evidence"]["checks"] = []
        self.assertEqual(check(missing), "pending")


class NativeFixtures(unittest.TestCase):
    def test_bundle_pins_one_root_and_prompts_share_objective(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()/"pilot"
            native_benchmark.prepare(root, ["catalog-filter"], "test-model", "medium", 60, 42, "a"*40)
            trial = root/"catalog-filter"
            manifest = engine.load(trial/"trial.json")
            baseline = (trial/"baseline.txt").read_text().strip()
            self.assertTrue((trial/"smpstack.txt").read_text().startswith(baseline))
            self.assertEqual(engine.load(trial/"verifier/baseline.json")["status"],"FAIL")
            repo = trial/"source"
            clone = root/"separate-checkout"
            engine.git(root, "clone", str(trial/"source.bundle"),str(clone))
            self.assertEqual(engine.head(repo),engine.head(clone))
            self.assertEqual(engine.head(clone),manifest["base_revision"])
            self.assertEqual(engine.git(clone,"rev-list","--count","HEAD").strip(),b"1")
            self.assertFalse((clone/"verifier").exists())


class Policy(unittest.TestCase):
    def test_quarantine_cannot_enclose_active_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary).resolve()
            before=root/"before"
            after=root/"after"
            for path in (before,after):
                path.mkdir()
                (path/"SKILL.md").write_text(
                    f"---\nname: dev-mode\ndescription: Test skill\n---\n{path.name}\n")
            finding=root/"failure.json"
            engine.save(finding,dict(task="observed",revision="a"*40,evidence_kind="live-agent",
                                     outcome="BLOCKED",observation="recorded infrastructure block"))
            with self.assertRaisesRegex(ValueError,"quarantine"):
                policy_review.propose(before,after,finding,ROOT.parent)

    def test_matching_heldout_pairs_never_authorize_promotion(self):
        proposal = dict(state="PENDING_EVALUATION", skill="dev-mode", baseline_digest="a"*64,
                        candidate_digest="b"*64, failure_digest="c"*64, development_task="original")
        task = dict(base_revision="a"*40, contract_digest="d"*64, oracle_digest="e"*64,
                    model="test", effort="medium", wall_seconds=60)
        plan = dict(proposal_digest=engine.digest(proposal),
                    tasks=[dict(task,task=name) for name in ("heldout-a","heldout-b")])
        trials = []
        for t in plan["tasks"]:
            for arm, status in (("baseline","FAIL"),("candidate","PASS")):
                trials.append(dict(t,arm=arm,status=status,skill_digest=proposal[arm+"_digest"],
                                   candidate_revision="f"*40,evidence_digest="d"*64))
        results = dict(plan_digest=engine.digest(plan),trials=trials)
        decision = policy_review.evaluate(proposal,plan,results)
        self.assertEqual(decision["state"],"READY_FOR_INDEPENDENT_REVIEW")
        self.assertTrue(decision["approval_required"])
        with self.assertRaisesRegex(ValueError,"differs"):
            policy_review.evaluate(proposal,plan,dict(results,trials=[
                dict(trials[0],oracle_digest="c"*64),*trials[1:]]))
        with self.assertRaisesRegex(ValueError,"unscored"):
            policy_review.evaluate(proposal,plan,dict(results,trials=[
                dict(trials[0],status="BLOCKED"),*trials[1:]]))
