import tempfile
import unittest
from pathlib import Path
from aram_runtime import Store, ScriptedAdapter, ContractError
from aram_runtime.cognition import CognitionV1, ranking_score, contribution
from aram_runtime.dynamics import Drive, Dynamics, Observation, Snapshot
from aram_runtime.loop import Runtime, Policy


class Capture(ScriptedAdapter):
    def __init__(self, scripts):
        super().__init__(scripts)
        self.bundles = []

    def generate(self, bundle):
        self.bundles.append(bundle)
        return super().generate(bundle)


def finish(*speech):
    return {"route": "finish", "speech": list(speech)}


class CognitionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "aram.db"
        self.store = Store(self.path, use_fts=False)
        self.drives = [Drive(.3,.1,.3)]
        self.c = CognitionV1(self.store, self.drives)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def run_event(self, sid, eid, observation, query=None, scripts=None, policy=Policy()):
        a = Capture(scripts if scripts is not None else [finish("ok")])
        r = Runtime(self.store,a,policy,cognition=self.c).run(sid,eid,observation=observation,recall_query=query)
        return r,a

    def memory(self, title, progress=1., observation="measured result", tags=()):
        sid = self.store.session()
        eid = self.store.append(sid,"user",observation)
        ob = Observation(eid,1,progress=progress)
        result,_ = self.run_event(sid,eid,ob)
        self.assertEqual(result['status'],'ok')
        mid = self.store.commit(sid,eid,self.store.revision(),[{"kind":"experience.add","localKey":"m","payload":{
            "title":title,"observation":observation,"interpretation":"recorded","tags":list(tags)}}])[0]["id"]
        return sid,eid,mid,ob

    def event(self, sid=None, query=None, scripts=None, progress=None, policy=Policy()):
        sid = sid or self.store.session()
        eid = self.store.append(sid,"user","current synthetic test")
        ob = Observation(eid,1,progress=progress)
        r,a = self.run_event(sid,eid,ob,query,scripts,policy)
        return sid,eid,ob,r,a

    def recalls(self):
        return [dict(r) for r in self.store.db.execute("SELECT * FROM cognition_steps WHERE kind='recall' ORDER BY seq")]

    def test_recall_reaches_model_and_changes_state_before_finish(self):
        _,_,mid,old = self.memory("blue machine")
        _,_,ob,r,a = self.event(query="blue machine",scripts=[
            {"route":"read","need":{"kind":"experience.search","query":"blue machine"}},finish("ok")])
        self.assertEqual(r['status'],'ok')
        self.assertEqual(len(a.bundles),2)
        for b in a.bundles:
            self.assertEqual(b['runtime']['cognition']['recalled']['id'],mid)
            self.assertEqual(b['runtime']['cognition']['recalled']['observation'],"measured result")
        self.assertEqual(len(self.recalls()),1)
        ref = Dynamics(self.drives);ref.apply(old);ref.apply(ob)
        self.assertGreater(self.c.snapshot().e[0],ref.state.e[0])
        self.assertEqual(self.c.snapshot().q,ref.state.q)
        self.assertEqual(self.c.snapshot().mood,ref.state.mood)

    def test_ranking_and_explicit_search_separated(self):
        positive = Snapshot((.3,),(0.,),(.8,0.),(.8,0.))
        negative = Snapshot((.3,),(0.,),(-.8,0.),(-.8,0.))
        self.assertGreater(ranking_score(1,positive,(1.,0.)),ranking_score(0,positive,(-1.,0.)))
        self.assertGreater(ranking_score(1,negative,(-1.,0.)),ranking_score(0,negative,(1.,0.)))
        _,_,mid,_=self.memory("blue machine")
        _,_,_,r,a=self.event(scripts=[{"route":"read","need":{"kind":"experience.search","query":"blue machine"}},finish("ok")])
        self.assertEqual(r['status'],'ok')
        self.assertEqual(a.bundles[1]['runtime']['observations'][0]['data'][0]['id'],mid)
        self.assertIsNone(a.bundles[0]['runtime']['cognition']['recalled'])
        self.assertEqual(self.recalls(),[])

    def test_retry_exactly_once_and_conflict(self):
        self.memory("blue machine")
        sid,eid,ob,r,_=self.event(query="blue machine",scripts=["invalid"])
        self.assertEqual(r['status'],'failed')
        snapshot=self.c.snapshot()
        self.assertEqual(len(self.recalls()),1)
        r,_=self.run_event(sid,eid,Observation(eid,2),"blue machine")
        self.assertEqual(r['status'],'failed')
        self.assertEqual(self.c.snapshot(),snapshot)
        r,_=self.run_event(sid,eid,ob,"blue machine")
        self.assertEqual(r['status'],'ok')
        self.assertEqual(self.c.snapshot(),snapshot)
        self.assertEqual(len(self.recalls()),1)

    def test_cooldown_and_semantic_filter(self):
        self.memory("blue machine")
        for query in ("blue machine","blue machine","unknown topic","blue machine"):
            _,_,_,r,a=self.event(query=query)
            self.assertEqual(r['status'],'ok')
        self.assertEqual(len(self.recalls()),2)

    def test_budget_omits_optional_recall(self):
        self.memory("blue machine",observation="x"*1000)
        _,_,_,r,a=self.event(query="blue machine",policy=Policy(input_budget=1250,output_budget=100,total_budget=3000))
        self.assertEqual(r['status'],'ok')
        self.assertIsNone(a.bundles[0]['runtime']['cognition']['recalled'])
        self.assertEqual(self.recalls(),[])

    def test_delete_recall_suffix_and_replay(self):
        _,_,m1,o1=self.memory("first machine")
        _,_,_,o2=self.memory("second machine",-1.)
        _,_,o3,r,_=self.event(query="first machine")
        self.assertEqual(r['status'],'ok')
        _,_,o4,r,_=self.event(query="second machine")
        self.assertEqual(r['status'],'ok')
        self.assertEqual(len(self.recalls()),2)
        self.store.delete_experience(m1)
        self.assertEqual(self.recalls(),[])
        ref=Dynamics(self.drives)
        for o in (o1,o2,o3,o4):ref.apply(o)
        self.assertEqual(self.c.snapshot(),ref.state)

    def test_purge_raw_source_and_reopen(self):
        origin,_,_,_=self.memory("blue machine")
        _,_,ob,r,_=self.event(query="blue machine")
        self.assertEqual(r['status'],'ok')
        self.store.close();self.store=Store(self.path,use_fts=False)
        self.c=CognitionV1(self.store,self.drives)
        self.assertEqual(len(self.recalls()),1)
        self.store.purge_session(origin)
        self.assertEqual(self.recalls(),[])
        ref=Dynamics(self.drives);ref.apply(ob)
        self.assertEqual(self.c.snapshot(),ref.state)
        with self.assertRaises(ContractError): CognitionV1(self.store,[Drive(.4,.1,.3)])

    def test_reinterpret_invalidation_and_model_write_boundary(self):
        origin,eid,mid,old=self.memory("blue machine")
        _,_,ob,r,_=self.event(query="blue machine")
        self.assertEqual(r['status'],'ok')
        self.store.commit(origin,eid,self.store.revision(),[{"kind":"experience.reinterpret","localKey":"v2","payload":{"id":mid,"version":1,"interpretation":"updated"}}])
        self.assertEqual(self.recalls(),[])
        ref=Dynamics(self.drives);ref.apply(old);ref.apply(ob)
        self.assertEqual(self.c.snapshot(),ref.state)
        with self.assertRaises(ContractError):Runtime(self.store,Capture([]),Policy(allow_memory=True),cognition=self.c)

    def test_default_runtime_unchanged_and_invalid_source(self):
        sid=self.store.session();eid=self.store.append(sid,"user","normal")
        a=Capture([finish("ok")]);r=Runtime(self.store,a).run(sid,eid)
        self.assertEqual(r['status'],'ok')
        self.assertNotIn('cognition',a.bundles[0]['runtime'])
        sid=self.store.session();eid=self.store.append(sid,"user","synthetic")
        r,_=self.run_event(sid,eid,Observation(eid,1,sources=('untracked',)))
        self.assertEqual(r['status'],'failed')
        self.assertEqual(self.store.db.execute('SELECT count(*) FROM cognition_steps').fetchone()[0],0)


    def test_stale_retry_after_other_session_observation(self):
        self.memory("blue machine")
        sid,eid,ob,r,_=self.event(query="blue machine",scripts=["invalid"])
        self.assertEqual(r["status"],"failed")
        self.event()
        before=self.c.snapshot()
        r,a=self.run_event(sid,eid,ob,"blue machine")
        self.assertEqual((r["status"],r["calls"],len(a.bundles)),("failed",0,0))
        self.assertEqual(self.c.snapshot(),before)

    def test_committed_recall_never_omitted_on_reentry(self):
        self.memory("blue machine")
        sid=self.store.session()
        eid=self.store.append(sid,"user","current synthetic test")
        class BudgetCapture(Capture):
            def measure(self,b):
                r=b.get("runtime",{})
                c=r.get("cognition",{})
                if r.get("observations") and c.get("recalled"):
                    return 10000
                return super().measure(b)
        a=BudgetCapture([{"route":"read","need":{"kind":"experience.search","query":"blue machine"}},finish("ok")])
        r=Runtime(self.store,a,Policy(input_budget=4000,total_budget=20000,output_budget=1000),
                  cognition=self.c).run(sid,eid,observation=Observation(eid,1),recall_query="blue machine")
        self.assertEqual((r["status"],r["calls"],len(a.bundles)),("failed",1,1))
        self.assertIsNotNone(a.bundles[0]["runtime"]["cognition"]["recalled"])
        self.assertEqual(len(self.recalls()),1)

    def test_event_trace_retains_drive_change_arousal(self):
        engine=Dynamics([Drive(.3,.1,.3)])
        state=engine.apply(Observation("measured",1,fulfillment=(0.,),progress=0.))
        self.assertEqual(state.outcome,0.)
        self.assertEqual(state.error,0.)
        self.assertAlmostEqual(contribution(state)[0],0.)
        self.assertAlmostEqual(contribution(state)[1],.05)
        self.assertIsNone(contribution(engine.apply(Observation("idle",1))))

    def test_revision_change_before_dispatch_rejected(self):
        origin,_,_,_=self.memory("blue machine")
        sid=self.store.session()
        eid=self.store.append(sid,"user","current synthetic test")
        store=self.store
        class StaleCapture(Capture):
            changed=False
            def measure(self,b):
                if not store.db.in_transaction and not self.changed:
                    self.changed=True
                    store.purge_session(origin)
                return super().measure(b)
        a=StaleCapture([finish("ok")])
        r=Runtime(store,a,cognition=self.c).run(sid,eid,observation=Observation(eid,1))
        self.assertEqual((r["status"],r["calls"],len(a.bundles)),("failed",0,0))



    def test_knowledge_explicit_read_never_adds_affect_recall(self):
        _,_,mid,old=self.memory("invented term",tags=("Knowledge","vocabulary"))
        self.assertIn("knowledge",self.store.get([mid])[0]["tags"])
        _,_,ob,r,a=self.event(query="invented term",scripts=[
            {"route":"read","need":{"kind":"experience.search","query":"invented term","tag":"knowledge"}},
            {"route":"read","need":{"kind":"experience.get","ids":[mid]}},
            finish("ok")])
        self.assertEqual(r["status"],"ok")
        self.assertEqual(a.bundles[2]["runtime"]["observations"][-1]["data"][0]["id"],mid)
        self.assertTrue(all(b["runtime"]["cognition"]["recalled"] is None for b in a.bundles))
        self.assertEqual(self.recalls(),[])
        ref=Dynamics(self.drives);ref.apply(old);ref.apply(ob)
        self.assertEqual(self.c.snapshot(),ref.state)

    def test_knowledge_mixed_tags_rejected_and_experience_still_recalled(self):
        sid=self.store.session()
        eid=self.store.append(sid,"user","mixed source")
        with self.assertRaises(ContractError):
            self.store.commit(sid,eid,self.store.revision(),[{"kind":"experience.add","localKey":"m","payload":{
                "title":"mixed","observation":"mixed source","interpretation":"mixed","tags":["knowledge","experience"]}}])
        _,_,mid,_=self.memory("blue machine",tags=("experience",))
        _,_,_,r,a=self.event(query="blue machine")
        self.assertEqual(r["status"],"ok")
        self.assertEqual(a.bundles[0]["runtime"]["cognition"]["recalled"]["id"],mid)
        self.assertEqual(len(self.recalls()),1)

    def test_v13_config_migration_preserves_existing_journal(self):
        from aram_runtime.store import dump
        from dataclasses import asdict
        self.memory("blue machine")
        self.event(query="blue machine")
        before=self.c.snapshot()
        prior=dump({"version":2,"policy":"affect-v1.3","timeUnit":"synthetic_tick",
                    "drives":[asdict(d) for d in self.drives]})
        self.store.db.execute("UPDATE cognition_meta SET config=?",(prior,))
        self.c=CognitionV1(self.store,self.drives)
        self.assertEqual(self.c.snapshot(),before)
        self.assertEqual(len(self.recalls()),1)
        self.assertEqual(self.c.trajectory()["policyVersion"],"affect-v1.4")


if __name__=='__main__':unittest.main()
