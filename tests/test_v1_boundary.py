import unittest
from aram_runtime import Store, ScriptedAdapter, ContractError
from aram_runtime.cognition import CognitionV1
from aram_runtime.dynamics import Drive, Dynamics, Observation
from aram_runtime.observation import ObservedTurn, Measurement, parse_observation, observation_messages
from aram_runtime.loop import Runtime


def proposal(status="known", kind="task_result", quote="result"):
    return f"@observe {status}\nquote: {quote}\nentity: machine\ntopic: test\nkind: {kind}\ndetail: observed result\n@end"


class V1BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.s=Store(":memory:")
        self.drives=[Drive(.3,.1,.3)]
        self.c=CognitionV1(self.s,self.drives)

    def tearDown(self):
        self.s.close()

    def run_ob(self, turn, sid=None, output="ok"):
        sid=sid or self.s.session()
        eid=self.s.append(sid,"user","result")
        a=ScriptedAdapter([{"route":"finish","speech":[output]}])
        r=Runtime(self.s,a,cognition=self.c).run(sid,eid,observation=turn)
        return sid,eid,r

    def measured(self, progress, prediction=None):
        return ObservedTurn(proposal(),1,Measurement("independent fixture",progress=progress),prediction)

    def test_observation_authority(self):
        self.assertEqual(observation_messages("result")[1]["content"],"result")
        self.assertEqual(parse_observation(proposal(),"result")["kind"],"task_result")
        for raw in (proposal(quote="invented"),proposal().replace("detail:","reward:"),proposal(kind="new")):
            _,_,r=self.run_ob(ObservedTurn(raw,1))
            self.assertEqual(r["status"],"failed")
        self.assertEqual(self.c.trajectory()["steps"],[])
        _,_,r=self.run_ob(ObservedTurn(proposal(),1))
        self.assertEqual(r["status"],"ok")
        self.assertIsNone(self.c.snapshot().outcome)
        _,_,r=self.run_ob(self.measured(.8))
        self.assertEqual(r["status"],"ok")
        self.assertAlmostEqual(self.c.snapshot().outcome,.8)
        self.assertEqual(self.c.trajectory()["steps"][-1]["input"]["evidence"]["measurementEvidence"],"independent fixture")

    def test_unknown_not_failure(self):
        _,_,r=self.run_ob(ObservedTurn(proposal("unknown","-"),1,Measurement("fixture",progress=-1.)))
        self.assertEqual(r["status"],"failed")
        _,_,r=self.run_ob(ObservedTurn(proposal("unknown","-"),1))
        self.assertEqual(r["status"],"ok")
        self.assertIsNone(self.c.snapshot().error)

    def test_pending_prediction_frozen_and_exactly_once(self):
        _,origin,r=self.run_ob(self.measured(1.))
        self.assertEqual(r["status"],"ok")
        target=("machine","test","task_result")
        p=self.c.predict("future",origin,target)
        self.assertEqual(p["status"],"pending")
        self.assertAlmostEqual(p["expected"],1.)
        self.run_ob(self.measured(-1.))
        self.assertEqual(self.c.predict("future",origin,target),p)
        _,_,r=self.run_ob(self.measured(-.5,"future"))
        self.assertEqual(r["status"],"ok")
        self.assertAlmostEqual(self.c.snapshot().expected,1.)
        self.assertAlmostEqual(self.c.snapshot().error,-1.5)
        before=self.c.snapshot()
        _,_,r=self.run_ob(self.measured(-.5,"future"))
        self.assertEqual(r["status"],"failed")
        self.assertEqual(before,self.c.snapshot())
        self.assertEqual(self.c.trajectory()["predictions"][0]["status"],"resolved")

    def test_cancel_and_purge_prediction(self):
        sid,origin,_=self.run_ob(self.measured(.5))
        self.c.predict("future",origin,("machine","test","task_result"))
        self.c.cancel_prediction("future")
        self.c.cancel_prediction("future")
        _,_,r=self.run_ob(self.measured(.5,"future"))
        self.assertEqual(r["status"],"failed")
        self.s.purge_session(sid)
        self.assertEqual(self.c.trajectory()["predictions"],[])

    def test_other_review_and_rollback(self):
        turn=ObservedTurn(proposal("other","novel"),1)
        for _ in range(4): self.run_ob(turn)
        with self.assertRaises(ContractError): self.c.review_kind("novel",review="distinct",heldout_evidence="fixture")
        self.run_ob(turn)
        self.assertEqual(self.c.other_candidates()["novel"]["sessionCount"],5)
        self.c.review_kind("novel",review="operator attestation",heldout_evidence="fixture")
        self.run_ob(turn)
        self.assertEqual(self.c.trajectory()["steps"][-1]["input"]["target"][-1],"novel")
        self.c.revoke_kind("novel")
        self.assertEqual(len(self.c.trajectory()["steps"]),6)
        self.assertEqual(self.c.trajectory()["steps"][-1]["effectiveTarget"][-1],"other")
        self.assertEqual(self.c.trajectory()["kindReviews"],[])
        self.assertEqual(self.c.other_candidates()["novel"]["sessionCount"],6)

    def test_trajectory_replay_correction_and_reset(self):
        sid,eid,_=self.run_ob(self.measured(1.))
        _,eid2,_=self.run_ob(self.measured(.5))
        t=self.c.trajectory()
        self.assertEqual(t,self.c.trajectory())
        self.assertEqual(t["schemaVersion"],1)
        self.assertEqual(t["timeUnit"],"synthetic_tick")
        self.assertEqual(t["steps"][0]["after"],t["steps"][1]["before"])
        self.c.correct_observation(sid,eid,self.measured(-1.))
        ref=Dynamics(self.drives)
        target=("machine","test","task_result")
        ref.apply(Observation(eid,1,target=target,progress=-1.))
        ref.apply(Observation(eid2,1,target=target,progress=.5))
        self.assertEqual(self.c.snapshot(),ref.state)
        self.assertNotEqual(t["digest"],self.c.trajectory()["digest"])
        self.c.reset()
        self.assertEqual(self.c.snapshot(),Dynamics(self.drives).state)
        self.assertEqual(self.s.event(sid,eid)["content"],"result")

    def test_legacy_migration(self):
        from aram_runtime.store import dump
        from dataclasses import asdict
        self.s.db.execute("UPDATE cognition_meta SET config=?",(dump({"version":1,"drives":[asdict(x) for x in self.drives]}),))
        self.c=CognitionV1(self.s,self.drives)
        self.assertEqual(self.c.trajectory()["config"]["version"],2)


    def test_review_deletion_and_reapproval_do_not_restore_old_classification(self):
        turn=ObservedTurn(proposal("other","novel"),1,Measurement("fixture",progress=.4))
        origins=[self.run_ob(turn) for _ in range(5)]
        self.c.review_kind("novel",review="distinct",heldout_evidence="operator fixture")
        self.run_ob(turn)
        self.assertEqual(self.c.trajectory()["steps"][-1]["effectiveTarget"][-1],"novel")
        self.s.purge_session(origins[0][0])
        self.assertEqual(self.c.trajectory()["kindReviews"],[])
        self.assertTrue(all(row["effectiveTarget"][-1]=="other" for row in self.c.trajectory()["steps"]))
        self.c.review_kind("novel",review="new review",heldout_evidence="operator fixture")
        self.run_ob(turn)
        targets=[row["effectiveTarget"][-1] for row in self.c.trajectory()["steps"]]
        self.assertEqual(targets,["other"]*5+["novel"])

    def test_observer_adapter_to_runtime(self):
        from aram_runtime.model_adapter import FlatTransformersAdapter
        class Tokenizer:
            def apply_chat_template(self, messages, **kw):
                self.messages=messages
                return [1,2,3]
            def encode(self, value, **kw):
                return [1,2,3]
        class Observer(FlatTransformersAdapter):
            def _generate_ids(self, ids):
                return proposal()
        tok=Tokenizer()
        a=Observer(None,tok,max_new_tokens=32)
        with self.assertRaises(ContractError): a.observe("result",elapsed=1,input_budget=2)
        turn=a.observe("result",elapsed=1,measurement=Measurement("world fixture",progress=.5))
        self.assertEqual(tok.messages[1]["content"],"result")
        _,_,r=self.run_ob(turn)
        self.assertEqual(r["status"],"ok")
        self.assertEqual(self.c.snapshot().outcome,.5)

if __name__=="__main__": unittest.main()
