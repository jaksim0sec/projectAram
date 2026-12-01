import tempfile
import unittest
from pathlib import Path
from aram_runtime import Store, ContractError, build_context, ScriptedAdapter


def proposal(kind, payload, key="p"):
    return {"kind": kind, "localKey": key, "payload": payload}


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "test.sqlite"
        self.s = Store(self.path)
        self.sid = self.s.session()
        self.e = self.s.append(self.sid, "user", "학교에서 그림을 그렸어")

    def tearDown(self):
        self.s.close()
        self.temp.cleanup()

    def commit(self, *ps):
        return self.s.commit(self.sid, self.e, self.s.revision(), list(ps))

    def experience(self, key="p"):
        return proposal("experience.add", {"title": "학교에서 그림", "observation": "학교에서 그림을 그림", "interpretation": "그림이 즐거웠다", "tags": ["그림"]}, key)

    def test_search_detail_reinterpret(self):
        eid = self.commit(self.experience())[0]["id"]
        candidate = self.s.search("학교", tag="그림")[0]
        self.assertEqual(candidate["id"], eid)
        self.assertNotIn("current_interpretation", candidate)
        self.assertEqual(self.s.search("학교에서")[0]["id"], eid)
        self.commit(proposal("experience.reinterpret", {"id": eid, "version": 1, "interpretation": "새 해석"}, "r"))
        self.assertEqual(self.s.get([eid])[0]["original_interpretation"], "그림이 즐거웠다")
        self.assertEqual(self.s.get([eid])[0]["current_interpretation"], "새 해석")
        self.assertEqual(self.s.search("새 해석")[0]["id"], eid)
        self.assertEqual(self.s.search('" OR *'), [])

    def test_idempotency_stale_atomic(self):
        revision = self.s.revision()
        p = self.experience()
        result = self.s.commit(self.sid, self.e, revision, [p])
        self.assertEqual(result, self.s.commit(self.sid, self.e, revision, [p]))
        with self.assertRaises(ContractError):
            self.s.commit(self.sid, self.e, revision, [self.experience("stale")])
        with self.assertRaises(ContractError):
            self.commit(self.experience("new"), proposal("core.patch", {}, "bad"))
        self.assertEqual(len(self.s.search()), 1)
        with self.assertRaises(ContractError):
            self.commit(self.experience("new"), self.experience("new"))
        self.assertEqual(len(self.s.search()), 1)

    def test_context_50_turns_correction_restart(self):
        self.commit(proposal("working.patch", {"constraints": "반말", "referents": "아람"}))
        for i in range(50):
            self.s.append(self.sid, "assistant", "응 " + str(i))
            self.e = self.s.append(self.sid, "user", "맥락 유지 " + str(i))
        self.commit(proposal("working.patch", {"constraints": "존댓말"}))
        self.s.close()
        self.s = Store(self.path)
        b = build_context(self.s, self.sid, self.e, ScriptedAdapter(), budget=2500)
        self.assertEqual(b["workingContext"]["constraints"]["value"], "존댓말")
        self.assertEqual(b["workingContext"]["referents"]["value"], "아람")
        self.assertEqual(b["event"]["requestText"], "맥락 유지 49")
        self.assertGreater(b["omissions"]["history"], 0)
        self.assertTrue(b["historyDigest"]["entries"])
        self.assertLessEqual(ScriptedAdapter.measure(b), 2500)
        self.assertEqual(self.s.context_range(self.sid)[0]["content"], "학교에서 그림을 그렸어")

    def test_session_isolation_budget_and_script(self):
        sid = self.s.session()
        eid = self.s.append(sid, "user", "새 대화")
        with self.assertRaises(ContractError):
            self.s.event(sid, self.e)
        b = build_context(self.s, sid, eid, ScriptedAdapter())
        self.assertEqual(b["recentMessages"], [])
        self.assertEqual(b["workingContext"], {})
        self.assertEqual(ScriptedAdapter([{"speech": "안녕"}]).generate(b), {"speech": "안녕"})
        with self.assertRaises(ContractError):
            build_context(self.s, sid, eid, ScriptedAdapter(), budget=10)
        big = self.s.append(sid, "user", "가"*2000)
        with self.assertRaises(ContractError):
            build_context(self.s, sid, big, ScriptedAdapter(), budget=1000)

    def test_self_independent_evidence_and_delete(self):
        a = self.commit(self.experience())[0]["id"]
        sid2 = self.s.session()
        e2 = self.s.append(sid2, "user", "두 번째 경험")
        b = self.s.commit(sid2, e2, self.s.revision(), [self.experience()])[0]["id"]
        with self.assertRaises(ContractError):
            self.commit(proposal("self.patch", {"key": "style", "value": "차분함", "version": 0, "evidence": [a, a]}, "self"))
        self.commit(proposal("self.patch", {"key": "style", "value": "차분함", "version": 0, "evidence": [a, b]}, "self"))
        self.assertEqual(self.s.db.execute("SELECT value FROM self_state").fetchone()[0], "차분함")
        self.s.purge_session(self.sid)
        self.assertEqual(self.s.search()[0]["id"], b)
        self.assertEqual(self.s.db.execute("SELECT count(*) FROM self_state").fetchone()[0], 0)
        self.assertEqual(self.s.db.execute("SELECT count(*) FROM self_history").fetchone()[0], 0)
        self.assertEqual(build_context(self.s, sid2, e2, ScriptedAdapter())["selfSnapshot"], [])
        with self.assertRaises(ContractError):
            self.s.get([a])
        with self.assertRaises(ContractError):
            self.s.event(self.sid, self.e)

    def test_delete_experience_preserves_raw_and_invalidates_receipt(self):
        rev = self.s.revision()
        ps = [self.experience()]
        eid = self.s.commit(self.sid, self.e, rev, ps)[0]["id"]
        self.s.delete_experience(eid)
        self.assertEqual(self.s.search("학교에서"), [])
        self.assertEqual(self.s.event(self.sid, self.e)["content"], "학교에서 그림을 그렸어")
        self.assertTrue(self.s.commit(self.sid, self.e, rev, ps)[0]["invalidated"])

    def test_goal_notes_and_purge(self):
        gid = self.commit(proposal("goal.upsert", {"title": "그림"}))[0]["id"]
        self.assertEqual(build_context(self.s, self.sid, self.e, ScriptedAdapter())["goals"][0]["id"], gid)
        sid2 = self.s.session()
        e2 = self.s.append(sid2, "user", "그림이 아닌 다른 이야기")
        self.s.commit(sid2, e2, self.s.revision(), [proposal("goal.close", {"id": gid, "version": 1})])
        self.assertEqual(build_context(self.s, sid2, e2, ScriptedAdapter())["goals"], [])
        self.s.purge_session(sid2)
        self.assertEqual(self.s.db.execute("SELECT count(*) FROM goals").fetchone()[0], 0)

    def test_fallback_search(self):
        self.commit(self.experience())
        self.s.close()
        self.s = Store(self.path, use_fts=False)
        self.assertEqual(len(self.s.search("학교에서")), 1)
        self.assertEqual(self.s.search("%"), [])

    def test_two_connections_revision(self):
        rev = self.s.revision()
        other = Store(self.path)
        try:
            other.append(self.sid, "assistant", "다른 변경")
            with self.assertRaises(ContractError):
                self.s.commit(self.sid, self.e, rev, [self.experience()])
        finally:
            other.close()


if __name__ == "__main__":
    unittest.main()
