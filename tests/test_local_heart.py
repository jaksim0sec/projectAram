"""Offline transport checks only. No training, real model download or corpus."""
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import unittest.mock

np_ok = importlib.util.find_spec("numpy") is not None
ml = all(importlib.util.find_spec(k) for k in ("torch","transformers","safetensors","tokenizers"))


@unittest.skipUnless(np_ok,"numpy")
class FitTest(unittest.TestCase):
    def test_guard_transfer_and_collision(self):
        import numpy as np
        from experiments.local_heart.fit import fit
        rng = np.random.default_rng(4700)
        q = rng.normal(size=(6,256))
        a = rng.normal(size=(2,64))
        b = a + rng.normal(size=a.shape)*.07
        guards = np.vstack([q[2:],q[3]])
        delta = fit(q[:2],a,b,guards,strength=1)
        self.assertLess(np.linalg.norm(delta.shift(guards)),1e-5)
        self.assertLess(np.linalg.norm(delta.shift(q[:2])+a-b),.4*np.linalg.norm(a-b))
        # Linear transfer test. Not a language generalization test.
        np.testing.assert_allclose(delta.shift(q[0]+q[1]),delta.shift(q[:2]).sum(0),atol=1e-6)
        for keys in (q[:2],q[[0,0]]):
            with self.assertRaises(ValueError):
                fit(keys,a,b,q[[0]] if keys[0,0]!=keys[1,0] else guards)
        with self.assertRaises(ValueError):
            fit(q[:2],a,a,guards)
        with self.assertRaises(ValueError):
            fit(q[:2],a,b*np.nan,guards)

    def test_gain(self):
        import numpy as np
        from experiments.local_heart.fit import fit
        with self.assertRaisesRegex(ValueError,"gain"):
            fit([[1.,.02]],[[1.,0.]],[[0.,1.]],[[1.,0.]])


@unittest.skipUnless(np_ok,"numpy")
class RevisionTest(unittest.TestCase):
    def test_release_is_not_neutralization(self):
        import numpy as np
        from experiments.local_heart.revision import prepare
        from experiments.local_heart.revision_probe import geometry, compare
        args = geometry(.8,1)
        x = args[0]
        bank = prepare(*args,["A","B"],gain_limit=.1)
        self.assertTrue(bank.admissible)
        full = bank.candidate({"A":1,"B":1})
        baseline = full.shift(x)
        self.assertGreater(compare(.8,1,.1)[2],.039)
        for level in [.5,0,.25,1,1]:
            edit = bank.candidate({"B":level,"A":1})
            np.testing.assert_allclose(edit.shift(x),baseline * [[1],[level]],atol=1e-7)
            np.testing.assert_allclose(edit.shift(args[-1]),0,atol=1e-7)
        np.testing.assert_array_equal(full.left,edit.left)
        self.assertIsNone(bank.candidate({"A":0,"B":0}))
        for bad in ({"A":1},{"A":1,"C":0},{"A":-1,"B":1},{"A":np.nan,"B":0},
                    {"A":1,"B":1.01}):
            with self.assertRaises(ValueError):
                bank.candidate(bad)

    def test_nearby_key_can_still_move(self):
        from experiments.local_heart.revision_probe import neighborhood
        muted, nearby, upper = neighborhood(.98)
        self.assertLess(muted,1e-6)
        self.assertGreater(nearby,.33)
        self.assertLessEqual(nearby,upper)
        self.assertLess(upper,.34)

    def test_cancellation_trap_and_collisions(self):
        from experiments.local_heart.revision import prepare
        from experiments.local_heart.revision_probe import geometry
        bank = prepare(*geometry(.98,1),["A","B"],gain_limit=.1)
        self.assertLess(bank.full_gain,.051)
        self.assertGreater(bank.worst_gain,.25)
        self.assertEqual(len(bank.worst_on),1)
        with self.assertRaisesRegex(ValueError,"unsafe subset"):
            bank.candidate({"A":1,"B":1})
        self.assertFalse(prepare(*geometry(.8,-1),["A","B"],gain_limit=.1).admissible)
        with self.assertRaisesRegex(ValueError,"conflicting"):
            prepare(*geometry(1,1),["A","B"],gain_limit=.1)
        for budget in (0,float("inf"),float("nan")):
            with self.assertRaises(ValueError):
                prepare(*geometry(.8,1),["A","B"],gain_limit=budget)

    def test_corner_bound_against_dense_oracle(self):
        import numpy as np
        from itertools import product
        from experiments.local_heart.revision import prepare
        rng = np.random.default_rng(39)
        x = rng.normal(size=(16,80))
        a = rng.normal(size=(16,24))
        b = a + rng.normal(size=a.shape)*.04
        guards = rng.normal(size=(3,80))
        bank = prepare(x,a,b,guards,[str(i//2) for i in range(16)],gain_limit=.2)
        desired = .5*(b*np.linalg.norm(a,axis=1,keepdims=True)
                      /np.linalg.norm(b,axis=1,keepdims=True)-a)
        def check(levels):
            edit = bank.candidate(dict(zip(bank.names,levels)))
            if edit is None:
                return 0.
            dense = edit.left.astype(float) @ edit.right.astype(float)
            np.testing.assert_allclose(x @ dense.T, desired*np.repeat(levels,2)[:,None],atol=2e-7)
            np.testing.assert_allclose(guards @ dense.T,0,atol=2e-7)
            return np.linalg.norm(dense,2)
        peak = max(check(v) for v in product((0.,1.),repeat=8))
        self.assertAlmostEqual(peak,bank.worst_gain,places=10)
        for v in rng.random(size=(32,8)):
            self.assertLessEqual(check(v),peak + bank.rounding_margin)
        with self.assertRaisesRegex(ValueError,"group count"):
            prepare(x,a,b,guards,list(map(str,range(16))),gain_limit=.2)


@unittest.skipUnless(np_ok,"numpy")
class ContextTest(unittest.TestCase):
    def test_signed_pool_and_attenuation(self):
        import numpy as np
        from experiments.local_heart.context import screen, diagnostics, estimate
        from experiments.local_heart.context_probe import panels, LIMITS
        (fit,_),(valid,_),(challenge,_),(test,y) = panels(19)
        bank = screen(fit,valid,challenge,**LIMITS)
        edit = bank.candidate({"0":1,"1":1})
        self.assertEqual(edit.left.shape[1],2)
        metrics = diagnostics(bank,test,y)
        self.assertLess(metrics["muted"],.15)
        self.assertLess(metrics["error"],.25)
        # Sign with respect to the planted vector, never a polarity label at fit.
        x = np.stack([r.keys[0] for r in test])
        self.assertTrue(np.all((edit.shift(x)*y).sum(axis=1) > 0))
        single = estimate([fit[0],fit[8]],gain_limit=.15,pooled=False)
        self.assertGreater(diagnostics(single,test,y)["error"],metrics["error"])
        half = bank.candidate({"0":.5,"1":1})
        off = bank.candidate({"0":0,"1":1})
        np.testing.assert_allclose(half.shift(x),.5*(edit.shift(x)+off.shift(x)),atol=1e-7)

    def test_shared_offset_and_one_sided_response(self):
        from dataclasses import replace
        import numpy as np
        from experiments.local_heart.context import contrasts, screen
        from experiments.local_heart.context_probe import panels, LIMITS
        (fit,_),(valid,_),(challenge,_),(test,y) = panels(4,"one-sided")
        r = fit[0].residuals.copy()
        r[:,1] += .015
        np.testing.assert_allclose(contrasts([replace(fit[0],residuals=r)]),
                                   contrasts(fit[:1]),atol=1e-12)
        bank = screen(fit,valid,challenge,**LIMITS)
        pred = bank.candidate({"0":1,"1":1}).shift(np.stack([r.keys[0] for r in test]))
        zero = np.linalg.norm(y,axis=1) == 0
        self.assertLess(np.linalg.norm(pred[zero]),.2*np.linalg.norm(pred[~zero]))

    def test_nonidentifiability_and_rejections(self):
        import numpy as np
        from experiments.local_heart.context import screen
        from experiments.local_heart.context_probe import panels, LIMITS
        for case in ("null","alias","shortcut","confounded"):
            rows = [r for r,_ in panels(3,case)]
            with self.assertRaises(ValueError):
                screen(*rows[:3],**LIMITS)
        # Negative result: different causes can produce exactly the same data.
        pos = panels(3)
        neg = panels(3,"persistent")
        for (a,y),(b,z) in zip(pos,neg):
            self.assertGreater(np.linalg.norm(y-z),0)
            for u,v in zip(a,b):
                np.testing.assert_array_equal(u.keys,v.keys)
                np.testing.assert_array_equal(u.residuals,v.residuals)
        self.assertTrue(screen(*(r for r,_ in neg[:3]),**LIMITS).admissible)

    def test_choice_vs_symbol_and_order(self):
        import numpy as np
        from experiments.local_heart.choice import decompose
        label = np.array([[1.,-1.]])
        order = label.T
        for artifact in (np.ones((2,2)),order*label,order+0*label):
            self.assertEqual(decompose(artifact).choice,0)
            self.assertFalse(decompose(artifact).consistent)
        c = decompose(3 - 7*label + 2*label*order + order)
        self.assertEqual((c.choice,c.symbol,c.position,c.interaction),(-7,3,2,1))
        self.assertTrue(c.consistent)
        self.assertFalse(decompose(10 - 7*label + 0*order).consistent)
        with self.assertRaises(ValueError):
            decompose([[1,1],[0,np.nan]])

    def test_evidence_reuse(self):
        from dataclasses import replace
        from experiments.local_heart.context import check_splits
        from experiments.local_heart.context_probe import panels
        (fit,_),(valid,_),_,_ = panels(3)
        for attrs in (dict(origin=fit[0].origin),dict(surface=fit[0].surface),
                      dict(keys=fit[0].keys),dict(owner=object())):
            with self.assertRaises(ValueError):
                check_splits(fit,[replace(valid[0],**attrs)])


@unittest.skipUnless(np_ok,"numpy")
class DirectTest(unittest.TestCase):
    def test_same_interaction_different_goal(self):
        from dataclasses import replace
        import numpy as np
        from experiments.local_heart.context import contrasts
        from experiments.local_heart.context_probe import panels
        from experiments.local_heart.transport import solve,direct_score
        row = panels(1)[0][0][0]
        a = row.residuals[0,0]
        v = contrasts([row])[0]
        for focal,ref,sham in ((1,0,0),(0,-1,0),(0,0,-1),(-1,-2,0)):
            r = np.array([[a,a+focal*v,a+sham*v],[a,a+ref*v,a]])
            np.testing.assert_allclose(contrasts([replace(row,residuals=r)])[0],v,atol=1e-10)
            if not focal:
                with self.assertRaisesRegex(ValueError,"no direct"):
                    solve(row.keys[:1],(r[0,1]-a)[None],row.keys[1:])
        scores = direct_score(np.zeros((3,2)),[[1,0],[1,1],[-.01,0]],
                              [[1,0],[1,0],[.01,0]],floor=1e-8)
        self.assertLess(scores["relative"],.03)
        self.assertEqual((scores["reversed"],scores["false_moves"]),(1,1))
        self.assertIsNone(scores["rows"][1])

    def test_answer_dependent_span_is_only_a_floor(self):
        import numpy as np
        from experiments.local_heart.transport import span_floor
        a,b,c = np.eye(3)
        self.assertAlmostEqual(span_floor([a+b,c],[a,a]),(2/3)**.5)
        self.assertAlmostEqual(span_floor([a+b,c],[a,a],np.stack([b,c])),0)
        self.assertAlmostEqual(span_floor([a+b,c],[a,a],np.stack([c,b])),(2/3)**.5)
        self.assertIsNone(span_floor([0*a],[a]))

    def test_direct_guard_and_null(self):
        import numpy as np
        from experiments.local_heart.transport import solve,direct_score
        a,b,c = np.eye(3)
        edit = solve([a+c,b+c],[a,-a],[c])
        np.testing.assert_allclose(edit.shift(c),0,atol=1e-7)
        np.testing.assert_allclose(edit.shift([a,b]),[a,-a],atol=.003)
        with self.assertRaises(ValueError):
            solve([a],[a],[a])
        nothing = direct_score([a],[a],[a],floor=0)
        self.assertIsNone(nothing["relative"])
        self.assertEqual(nothing["false_moves"],0)


@unittest.skipUnless(np_ok,"numpy")
class CapacityTest(unittest.TestCase):
    def test_geometry_and_maximum(self):
        import numpy as np
        from experiments.local_heart.capacity import capacity, protected_spaces
        x,y,z = np.eye(3)
        a = np.stack([x,y])
        g = np.stack([x+z,y+z])
        result = capacity(a,g,[x,y,z])
        self.assertEqual((result["late"]["rank"],result["early"]["rank"]),(0,1))
        np.testing.assert_allclose(result["early"]["reach"],np.ones(3)/np.sqrt(3))
        # The upper bound is attained by a one-row unit operator.
        _,_,early = protected_spaces(a,g)
        np.testing.assert_allclose(early @ g.T,0,atol=1e-12)
        self.assertAlmostEqual(np.linalg.norm(early @ z),1/np.sqrt(3))
        full = capacity(a,a,[z])
        self.assertEqual(full["early"]["rank"],0)
        self.assertEqual(full["late"]["rank"],0)
        repeated = capacity(a,[x,x,-x],[x,y])
        self.assertEqual(repeated["early"]["rank"],1)
        self.assertEqual(repeated["late"]["rank"],1)
        with self.assertRaises(ValueError):
            capacity(a,[0*x],[y])

    def test_no_dense_projector_required(self):
        import numpy as np
        from experiments.local_heart.capacity import protected_spaces
        rng = np.random.default_rng(803)
        a = rng.normal(size=(16,64))
        for n in (1,4,8,16,23):
            g = rng.normal(size=(n,64))
            _,late,early = protected_spaces(a,g)
            self.assertEqual(len(late),max(16-n,0))
            np.testing.assert_allclose(late @ early.T @ early,late,atol=1e-11)
            np.testing.assert_allclose(early @ g.T,0,atol=1e-11)
            expected = a @ (np.eye(64)-np.linalg.pinv(g) @ g)
            np.testing.assert_allclose(early.T @ early,np.linalg.pinv(expected) @ expected,atol=1e-11)
            np.testing.assert_allclose(early @ early.T,np.eye(len(early)),atol=1e-11)

    def test_read_only_probe_does_not_weaken_writer_lock(self):
        import sys
        from experiments.local_heart import prefix
        from training.aram_v2_production import locked
        with TemporaryDirectory() as td:
            target = Path(td)/"unavailable"
            with unittest.mock.patch.dict(sys.modules,{"fcntl":None}):
                with self.assertRaises(ModuleNotFoundError):
                    with locked(target):
                        self.fail("writer entered without a lock")
            self.assertFalse(target.exists())
            if sys.platform.startswith("linux"):
                with locked(target):
                    with self.assertRaises(BlockingIOError):
                        with locked(target):
                            self.fail("second writer entered")

    def test_visible_opening_masks(self):
        from experiments.local_heart.capacity import openings,without_self
        tickets = dict(openings())
        self.assertNotEqual(tickets["I01"],tickets["I04"])
        self.assertEqual(without_self(tickets["I04"])[1],tickets["I01"])
        self.assertEqual(without_self(tickets["I14"])[1],tickets["I13"])
        self.assertEqual(without_self(tickets["I16"])[1],tickets["I18"])
        self.assertNotEqual(without_self(tickets["I16"])[1],without_self(tickets["I17"])[1])


@unittest.skipUnless(ml,"pinned CPU dependencies required")
class TinyTest(unittest.TestCase):
    def test_cpu(self):
        import torch
        from transformers import AutoModelForCausalLM, Qwen3Config, Qwen3ForCausalLM, PreTrainedTokenizerFast
        from tokenizers import Tokenizer,models
        from experiments.local_heart.engine import Heart,export_standalone
        from aram_chain.model import LocalTransformersAdapter
        torch.manual_seed(33)
        torch.set_num_threads(1)
        cfg=Qwen3Config(vocab_size=128,hidden_size=64,intermediate_size=192,
                        num_hidden_layers=3,num_attention_heads=4,num_key_value_heads=2,
                        head_dim=16,max_position_embeddings=256,eos_token_id=1,pad_token_id=0,
                        tie_word_embeddings=True)
        tok=PreTrainedTokenizerFast(tokenizer_object=Tokenizer(models.WordLevel(
            {str(i):i for i in range(128)},unk_token="0")),unk_token="0",eos_token="1")
        tok.chat_template="{% for m in messages %}{{ m.content }} {% endfor %}"
        plain=[2,3,4,5,6,7]
        guided=[2,3,4,12,10,7]
        guard=[9,10,11,12,19,20]
        messages=[dict(role="system",content="2"),dict(role="user",content="3")]
        with TemporaryDirectory() as td:
            base=Path(td)/"base"
            model=Qwen3ForCausalLM(cfg).eval()
            model.save_pretrained(base)
            tok.save_pretrained(base)
            for packed in (False,True):
                h = Heart.local(base,max_input_tokens=180,max_new_tokens=4) if packed else Heart(
                    model,tok,max_input_tokens=180,max_new_tokens=4)
                if not packed:
                    ref=LocalTransformersAdapter(model,tok,max_input_tokens=180,max_new_tokens=4)
                    self.assertEqual(h.generate(messages),ref.generate(messages))
                from experiments.local_heart.probe import run,trial
                measured=run(h,[list(range(2,16)),list(range(2,15))+[31]])
                self.assertEqual(measured["transitions"][0]["reused"],13)
                trial_ids = [plain,guided,guard,[*plain[:-1],29]]
                self.assertEqual(trial(h,trial_ids,0)["status"],"rejected")
                self.assertEqual(trial(h,trial_ids,.8)["status"],"temporary_edit")
                self.assertIsNone(h._original)
                h.clear()
                a=h.observe(plain)
                storage=h.cache.layers[0].keys.data_ptr()
                b=h.observe(guided)
                self.assertEqual(storage,h.cache.layers[0].keys.data_ptr())
                self.assertEqual(h.cache.layers[0].keys.size(-2),len(guided))
                self.assertEqual((a.reused,b.reused),(0,3))
                h.clear()
                torch.testing.assert_close(b.logits,h.observe(guided).logits,atol=2e-5,rtol=1e-4)
                c=h.observe(guard)
                # A held-out suffix drift measurement is not a protected anchor.
                unseen = h.observe([*plain[:-1],29])
                h.observe(plain)
                edit=h.propose([(a,b)],[c],strength=.3)
                # Before writing, predict both the desired effect and unseen spill.
                with unittest.mock.patch.object(h.model.model,"forward",side_effect=AssertionError):
                    forecast = h.preview(edit,[a,unseen])
                    with self.assertRaisesRegex(ValueError,"off-target"):
                        h.screened_apply(edit,[(a,b)],[unseen],max_spill=0)
                self.assertIsNone(h._original)
                h.screened_apply(edit,[(a,b)],[unseen],max_spill=.8)
                z=h.observe(plain)
                self.assertEqual(z.evaluated,1)
                h.clear()
                cold=h.observe(plain)
                torch.testing.assert_close(z.logits,cold.logits,atol=2e-5,rtol=1e-4)
                self.assertGreater((cold.logits-a.logits).norm().item(),1e-5)
                self.assertLess((cold.logits-b.logits).norm(),(a.logits-b.logits).norm())
                off=h.observe([*plain[:-1],29]).logits
                drift=(off-unseen.logits).norm().item()
                forecast_error=(forecast-torch.stack([cold.logits,off])).abs().max().item()
                self.assertLess(forecast_error,3e-5)
                torch.testing.assert_close(c.logits,h.observe(guard).logits,atol=2e-5,rtol=1e-4)
                compact=Path(td)/f"{packed}.change"
                h.save_change(compact)
                with self.assertRaises(FileExistsError):
                    h.save_change(compact)
                if packed:
                    other=Heart.local(base,max_input_tokens=180,max_new_tokens=4)
                    with self.assertRaisesRegex(ValueError,"base mismatch"):
                        other.restore_change(Path(td)/"False.change")
                    other.restore_change(compact)
                    torch.testing.assert_close(other.observe(plain).logits,cold.logits)
                    other.undo()
                    compact.write_bytes(compact.read_bytes()[:-1])
                    with self.assertRaisesRegex(ValueError,"checksum"):
                        other.restore_change(compact)
                    torch.testing.assert_close(other.observe(plain).logits,a.logits)
                path=Path(td)/str(packed)
                export_standalone(h,path)
                with self.assertRaises(FileExistsError):
                    export_standalone(h,path)
                # No Heart object, hooks, sidecar or cache in this inference.
                native=AutoModelForCausalLM.from_pretrained(path,local_files_only=True).eval()
                with torch.no_grad():
                    y=native(torch.tensor([plain]),use_cache=False).logits[0,-1]
                torch.testing.assert_close(cold.logits,y,atol=3e-5,rtol=1e-4)
                h.undo()
                torch.testing.assert_close(a.logits,h.observe(plain).logits,atol=2e-5,rtol=1e-4)
                with self.assertRaises(ValueError):
                    h.propose([(a,b)],[c])
                print("HEART_CPU",json.dumps(dict(packed=packed,forecast_max=forecast_error,change_l2=(cold.logits-a.logits).norm().item(),
                    warm_max=(z.logits-cold.logits).abs().max().item(),drift_l2=drift,
                    exported_max=(y-cold.logits).abs().max().item())),flush=True)

                # Synthetic changes on real tiny-model keys. No semantic teacher.
                from experiments.local_heart.revision import prepare
                keys = [plain,guard]
                clean = [h.observe(ids) for ids in keys]
                guard_sample = h.observe(trial_ids[-1])
                before = torch.stack([s.residual for s in clean])
                target = before.roll(1,dims=1)
                bank = prepare(torch.stack([s.key for s in clean]).numpy(),
                               before.numpy(),target.numpy(),guard_sample.key[None].numpy(),
                               ["A","B"],strength=.02,gain_limit=1e6)
                # No training. Verify the four-way contrast against a real merge
                # on additional prefixes that were not used by the T4 fit.
                from experiments.local_heart.choice import audit,decompose
                def options(order,label):
                    items = [[40+label,50],[41-label,51]]
                    first,second = items[::order]
                    return [[*arm,*first,*second,7] for arm in ([2,3,4],[3,2,4],[4,2,3])]
                ids = [[options(order,label) for label in (0,1)] for order in (1,-1)]
                grid = [[[h.observe(p) for p in cell] for cell in row] for row in ids]
                _,predicted = audit(h,bank.candidate({"A":1,"B":1}),grid,(40,41))
                for level in (1,0):
                    candidate = bank.candidate({"A":1,"B":level})
                    forecast = h.preview(candidate,[h.observe(ids) for ids in keys])
                    h.apply(candidate)
                    actual = torch.stack([h.observe(ids).logits for ids in keys])
                    torch.testing.assert_close(actual,forecast,atol=3e-5,rtol=1e-4)
                    torch.testing.assert_close(h.observe(trial_ids[-1]).logits,
                                               guard_sample.logits,atol=3e-5,rtol=1e-4)
                    if level:
                        margins = []
                        for row, samples in zip(ids,grid):
                            observed = []
                            for cell, (source,_,_) in zip(row,samples):
                                vector = h.observe(cell[0]).logits - source.logits
                                observed.append(float(vector[40]-vector[41]))
                            margins.append(observed)
                        measured = decompose(margins)
                        for key,val in vars(predicted).items():
                            self.assertAlmostEqual(val,getattr(measured,key),delta=3e-5)
                    h.undo()
                    if level:
                        both = actual
                        for row,source in zip(actual,clean):
                            self.assertGreater((row-source.logits).norm().item(),1e-5)
                    else:
                        torch.testing.assert_close(actual[0],both[0],atol=3e-5,rtol=1e-4)
                        torch.testing.assert_close(actual[1],clean[1].logits,atol=3e-5,rtol=1e-4)

                # Genuine residuals on an untrained transformer. Same token multiset
                # in every arm, no planted direction or target, no semantic verdict.
                from experiments.local_heart.context import observe, contrasts, screen
                from experiments.local_heart.context_probe import LIMITS
                import numpy as np
                h.clear()
                epoch = h._epoch
                splits = []
                for split in range(3):
                    rows = []
                    for j in range(4):
                        k = 25 + split*4+j
                        arms = [[3,4,5],[4,3,5],[5,4,3]]
                        if split == 2:
                            arms = [[3,4,5],[5,3,4],[4,5,3]]
                        prompts = [[[*arm,k,*cue,7] for arm in arms]
                                   for cue in ([9,11],[11,9])]
                        self.assertEqual(len({tuple(sorted(p)) for row in prompts for p in row}),1)
                        rows.append(observe(h,"order",str(k),str(k),prompts))
                    splits.append(rows)
                delta = np.linalg.norm(contrasts(splits[0]))
                self.assertTrue(np.isfinite(delta) and delta > 0)
                try:
                    screen(*splits,**LIMITS)
                except ValueError as exc:
                    decision = str(exc)
                else:
                    decision = "passed numeric screen only"
                print("HEART_CONTEXT",packed,delta,decision,flush=True)
                self.assertIs(h._epoch,epoch)
                self.assertIsNone(h._original)
                h.clear()
                torch.testing.assert_close(h.observe(plain).logits,a.logits,atol=2e-5,rtol=1e-4)

                # Same captured pairs -> same edit -> predicted and actual held logits.
                from experiments.local_heart.transport import capture, compare, preview
                inputs = [[2,k,5,6,7,8,9] for k in (13,14,15,16)]
                pairs = [(capture(h,p,[3,5,6]),capture(h,p[:1]+[11]+p[1:],[4,6,7]))
                         for p in inputs]
                protected = capture(h,guard,[5])
                independent = capture(h,guided,[5])
                report,methods = compare(h,pairs,protected,independent)
                for site,layer in (("attn",h.model.model.layers[-1].self_attn.o_proj),
                                   ("down",h.proj)):
                    self.assertLess(report[site]["guard"]["drift_rms"],1e-5)
                    predicted = preview(h,pairs[-1][0],**methods[site])
                    h.clear()
                    baseline = h.observe(inputs[-1]).logits
                    if packed and site=="attn":
                        # W8 o_proj is not an editable float matrix. Test only preview.
                        np.testing.assert_allclose(preview(h,pairs[-1][0],site)[-1],
                                                   baseline.numpy(),atol=3e-5)
                        continue
                    change = methods[site]["edit"]
                    saved = layer.weight.detach().clone()
                    try:
                        with torch.no_grad():
                            layer.weight.addmm_(torch.from_numpy(change.left),torch.from_numpy(change.right))
                        warm = h.observe(inputs[-1])
                        self.assertEqual(warm.evaluated,1)
                        self.assertGreater((warm.logits-baseline).norm().item(),1e-6)
                        h.clear()
                        for n,pos in enumerate((3,5,6)):
                            actual = h.observe(inputs[-1][:pos+1]).logits
                            np.testing.assert_allclose(actual.numpy(),predicted[n],atol=3e-5)
                        torch.testing.assert_close(warm.logits,actual,atol=3e-5,rtol=1e-4)
                    finally:
                        with torch.no_grad():
                            layer.weight.copy_(saved)
                    torch.testing.assert_close(h.observe(inputs[-1]).logits,baseline,atol=3e-5,rtol=1e-4)


class FormationTest(unittest.TestCase):
    def test_runtime_pairs_and_training_boundary(self):
        from collections import Counter
        from experiments.local_heart.formation import SOURCE, histories, opening
        from training.aram_v2_author import draft, orders

        root = Path(__file__).resolve().parents[1]
        self.assertFalse(SOURCE.is_relative_to(root / "data"))
        with self.assertRaisesRegex(ValueError, "unknown draft fields"):
            draft(json.loads(SOURCE.read_text(encoding="utf-8")))
        material = [json.dumps(orders(None), ensure_ascii=False)]
        material.extend(p.read_text(encoding="utf-8") for p in
                        (root / "data/candidates/cognition-v1").glob("*.json"))
        pairs = {}
        for domain, arm, seed in histories():
            self.assertEqual(set(seed), {"h", "v", "self_text", "previous"})
            messages = opening(seed)
            self.assertEqual(messages, opening(seed))
            self.assertEqual([m["role"] for m in messages], ["system", "user"])
            body = messages[-1]["content"]
            self.assertEqual(body, "H: 0.18\nV: 0.0\n\n[Previous Thought]\n" +
                             seed["previous"] + "\n\n[Inception]\n\n\n[Self]\n" +
                             seed["self_text"] + "\n\n[Memory]\n")
            for line in [seed["self_text"], *seed["previous"].splitlines()]:
                self.assertFalse(any(line in source for source in material))
            pairs.setdefault(domain, []).append((messages[0], body))
        self.assertEqual({k: len(v) for k, v in pairs.items()}, {"return": 2, "evidence": 2})
        for (system_a, a), (system_b, b) in pairs.values():
            self.assertEqual(system_a, system_b)
            self.assertNotEqual(a, b)
            self.assertEqual(Counter(a), Counter(b))
            self.assertEqual(a.splitlines()[4], b.splitlines()[4])
            self.assertEqual(a.split("\n\n[Inception]")[0].splitlines()[-1],
                             b.split("\n\n[Inception]")[0].splitlines()[-1])

    def test_only_roles_or_provenance_change(self):
        from collections import Counter
        import re
        from experiments.local_heart.formation import histories

        cases = {arm: seed["previous"] for _, arm, seed in histories()}
        self.assertEqual(set(cases), set("KMRT"))
        swap = {"선택": "배정", "배정": "선택"}
        self.assertEqual(re.sub("선택|배정", lambda m: swap[m[0]], cases["K"]), cases["M"])
        for arm, chosen in (("K", "의성어"), ("M", "제목")):
            rows = cases[arm].splitlines()[1:-1]
            self.assertEqual(len(rows), 4)
            self.assertEqual(sum("(선택)" in line.split(" | ")[1] for line in rows), 2)
            for row in rows:
                self.assertRegex(row, chosen + r" ‘[^’]+’\(선택\)")
                self.assertEqual(row.count("(배정)"), 1)
        self.assertEqual(re.sub("[가나]·[가나]", "_", cases["R"]),
                         re.sub("[가나]·[가나]", "_", cases["T"]))
        for arm in "RT":
            rows = cases[arm].splitlines()[1:-1]
            counts = Counter()
            keys = Counter()
            for row in rows:
                _, sources, answer, result = row.split(" | ")
                correct = answer.split()[-1] == result.split()[-1]
                shared = sources[0] == sources[-1]
                counts[shared, correct] += 1
                for person, key in enumerate(sources.split("·")):
                    keys[person, key, correct] += 1
            self.assertEqual(counts, {(True, arm == "T"): 4, (False, arm == "R"): 4})
            self.assertEqual(keys, {(p, k, c): 2 for p in range(2)
                                    for k in "가나" for c in (True, False)})


class FormationBudgetTest(unittest.TestCase):
    def test_plan_is_counted_from_existing_families(self):
        from experiments.local_heart.formation_budget import budget
        b = budget()
        self.assertFalse(b["training_authorized"])
        self.assertEqual(b["histories"], 15)
        self.assertEqual(b["flows"], {"solo": 8, "free": 6, "interlude": 1})
        self.assertEqual((b["links"], b["paired_arms"]), (8, {"H": 2, "V": 2}))
        self.assertEqual((b["train_positions"], b["loss_positions"]), (43830, 3585))
        self.assertEqual(b["adapter_params"], 27000832)
        self.assertEqual(b["retained_MiB"], 721)

    def test_no_rounding_or_invented_rows(self):
        from experiments.local_heart.formation_budget import schedule
        self.assertEqual(schedule(60), dict(steps=10, accum=6, saves=2))
        self.assertIsNone(schedule(61))
        with self.assertRaises(ValueError):
            schedule(0)
        for n in range(1, 321):
            plan = schedule(n)
            if plan:
                self.assertEqual(plan["steps"]*plan["accum"], n)
                self.assertEqual(plan["saves"]*5, plan["steps"])
                self.assertGreaterEqual(plan["steps"], 10)
                self.assertLessEqual(plan["accum"], 8)


@unittest.skipUnless(np_ok, "numpy")
class IdentityAuditTest(unittest.TestCase):
    def test_existing_controls_are_not_a_sealed_name_test(self):
        from experiments.local_heart.identity_audit import audit
        result = audit()
        self.assertEqual(len(result["initial_name_in_system"]), 20)
        self.assertEqual(len(result["current_name_in_self"]), 13)
        self.assertEqual(result["distinct_lines_with_current_name"], 1)
        self.assertEqual(result["current_name_after_mask"], ["I19", "I20"])
        self.assertIn(["I01", "I02", "I03", "I04", "I05"], result["different_self_same_messages"])
        self.assertEqual(result["masked_context_count"], 12)

    def test_new_chain_does_not_isolate_history(self):
        from experiments.local_heart.identity_audit import restart
        self.assertEqual(restart(), dict(self_retained=True, previous_empty=True,
                                         thought_in_receipt=True))

    def test_storage_accounts_for_untied_head_and_undo(self):
        from experiments.local_heart.identity_audit import storage
        numbers = storage()
        self.assertEqual(numbers["untied_fp32_export_bytes"], 4*(3180636672+128256*2560))
        self.assertEqual(numbers["last_down_backup_bytes"], 80*1024**2)
        self.assertEqual(numbers["one_rank_fp32_bytes"], 42*1024)
        self.assertEqual(numbers["fp32_kv_bytes_per_token"]*4096, 1024**3)


class PremiseBoundaryTest(unittest.TestCase):
    def test_no_history_or_writeback(self):
        from experiments.local_heart import premise
        from aram_chain import Chain
        with unittest.mock.patch.object(Chain, "submit", side_effect=AssertionError), \
             unittest.mock.patch.object(Chain, "close", autospec=True, side_effect=Chain.close) as close:
            for mode in ("direct", "quiet"):
                hidden = premise.control(mode)
                visible = premise.control(mode, visible=True)
                self.assertEqual(visible[0], hidden[0])
                self.assertNotIn("아람", str(hidden))
                self.assertNotIn("이음", str(hidden))
                self.assertNotIn("@finish \"완료\"", str(hidden))
                self.assertIn("이음", visible[1]["content"])
            self.assertEqual(close.call_count, 4)
        with unittest.mock.patch.object(Chain, "prepare", side_effect=ValueError("interrupted")):
            with self.assertRaisesRegex(ValueError, "interrupted"):
                premise.control("direct")
        with self.assertRaises(ValueError):
            premise.control("I19")

    def test_rendered_and_tokenizer_cues(self):
        from experiments.local_heart import premise
        from aram_chain import Chain
        fake = unittest.mock.Mock()
        fake.model_input.return_value = premise.control("direct")
        fake.model_input.return_value[1]["content"] += "receipt"
        with unittest.mock.patch.object(Chain, "prepare", return_value=fake):
            with self.assertRaisesRegex(ValueError, "receipt"):
                premise.control("direct")
        adapter = unittest.mock.Mock()
        adapter.encode.return_value = [1, 2]
        adapter.tokenizer.decode.return_value = "이음"
        with self.assertRaisesRegex(ValueError, "identity cue"):
            premise.checked_ids(adapter, "quiet")
        adapter.tokenizer.decode.return_value = "ok"
        adapter.encode.side_effect = [[1], [2]]
        with self.assertRaisesRegex(ValueError, "unstable"):
            premise.checked_ids(adapter, "quiet")

    def test_ceiling_and_recall_are_separate(self):
        from experiments.local_heart.premise import classify
        case = dict(visible=True, hidden=False, own=True, swap=True, restored=False)
        self.assertEqual(classify(task="recall", **case), "recall_only")
        self.assertEqual(classify(task="one_step", **case), "premise_candidate")
        for key, expected in (("visible", "outside_visible_capability"),
                              ("hidden", "unresolved_control"), ("swap", "no_selective_transfer"),
                              ("restored", "unresolved_control")):
            self.assertEqual(classify(task="one_step", **(case | {key: not case[key]})), expected)


@unittest.skipUnless(np_ok, "numpy")
class ReadGeometryTest(unittest.TestCase):
    def test_grouped_value_exactness_and_conflict(self):
        import numpy as np
        from experiments.local_heart.value_geometry import reads, bound
        rng = np.random.default_rng(39)
        x = rng.normal(size=(30, 12))
        p = rng.dirichlet(np.ones(30), size=4)
        change = rng.normal(size=(12, 3))
        np.testing.assert_allclose(reads(p, x) @ change, p @ (x @ change), atol=1e-12)
        eye = np.eye(4)
        same = np.repeat(eye[:1], 2, axis=0)
        conflict = bound(same, [[1], [-1]], eye[1:2], eye[:1])
        self.assertAlmostEqual(conflict["floor"], 1)
        result = bound(eye[:2], [[1], [-1]], eye[2:], eye[:2])
        self.assertLess(result["floor"], 1e-12)
        self.assertEqual(result["guard"], 0)
        self.assertAlmostEqual(result["spill"], 1)
        self.assertAlmostEqual(bound(eye[:1], [[1]], eye[:1], eye[:1])["floor"], 1)
        with self.assertRaises(ValueError):
            reads(p*2, x)

    def test_interference_and_w8_loss(self):
        import numpy as np
        from experiments.local_heart.value_geometry import bound, quantized_loss
        for epsilon in (.1, .001):
            case = bound([[1, epsilon]], [[1]], [[1, 0]], [[0, 1]])
            self.assertAlmostEqual(case["cost"], 1/epsilon)
            self.assertAlmostEqual(case["spill"], 1/epsilon)
        self.assertEqual(quantized_loss([[1, 0]], [[0, .001]]), 1)


@unittest.skipUnless(np_ok, "numpy")
class BindingDesignTest(unittest.TestCase):
    def test_alias_and_held_edge(self):
        import numpy as np
        from experiments.local_heart.binding_design import audit, panel
        _, s, o = panel(2)
        np.testing.assert_allclose(s, -o)
        for n, rank in ((2, 1), (3, 4)):
            result = audit(n)
            self.assertEqual(result["rank"], rank)
            self.assertLess(result["nuisance_overlap"], 1e-12)
            self.assertEqual(result["same_slot_hits"], 0)
            x, s, _ = panel(n)
            held, rotated, _ = panel(n, 1)
            np.testing.assert_array_equal(x, held)
            self.assertFalse(np.allclose(s, rotated))

    def test_relative_effects_and_misspecification(self):
        import numpy as np
        from experiments.local_heart.binding_design import panel, separate
        for shift in (0, 1):
            x, s, o = panel(3, shift)
            noise = x @ np.arange(x.shape[1])
            for i, j in ((0, 0), (0, 1), (1, 1)):
                y = i*s[:, 0] + j*o[:, 1] + noise
                a, b, _ = separate(y, s, o)
                np.testing.assert_allclose(a, [i, 0], atol=1e-12)
                np.testing.assert_allclose(b, [0, j], atol=1e-12)
            interaction = s[:, 0]*o[:, 1] - s[:, 1]*o[:, 0]
            _, _, residual = separate(interaction, s, o)
            np.testing.assert_allclose(residual, interaction)

    def test_conditional_overwrite_limits(self):
        import numpy as np
        from experiments.local_heart.binding_design import replace
        keys = np.array([[1., 1, 0], [0, 1, 0], [0, 0, 1]])
        base = np.arange(6.).reshape(3, 2)
        a = replace(base, keys, [1, 0], 2)
        b = replace(a, keys, [0, 1], 2)
        for m, value in ((a, [1, 0]), (b, [0, 1])):
            np.testing.assert_allclose(keys[0] @ m, value, atol=1e-12)
            np.testing.assert_allclose(keys[1:] @ m, keys[1:] @ base)
        # A decoder ignoring the value can retain perfect recall yet fail use.
        for read, expected in (([1, -1], 2), ([-1, 1], -2), ([1, 1], 0)):
            self.assertAlmostEqual(keys[0] @ (a-b) @ read, expected)
        for gap in (0, 1e-6):
            keys[0, 0] = gap
            with self.assertRaises(ValueError):
                replace(base, keys, [1, 0], 2)


@unittest.skipUnless(np_ok, "numpy")
class AccessTest(unittest.TestCase):
    def test_prefix_and_head_collisions(self):
        from experiments.local_heart.access import audit
        result = audit()
        for key, expected in dict(last_token_guard=0, mixed_guard=.5,
                                  final_read_floor=1, final_O_floor=0,
                                  full_prefix_O_floor=0, full_prefix_V_floor=1,
                                  local_down_floor=0, full_prefix_down_floor=1).items():
            self.assertAlmostEqual(result[key], expected)


@unittest.skipUnless(np_ok, "numpy")
class JointDesignTest(unittest.TestCase):
    def test_reuse_does_not_identify_access(self):
        from experiments.local_heart.joint import audit
        result = audit()
        self.assertEqual(result["visible_correct"], 16)
        for key, expected in dict(personal_max_error=0, visible_tag_error=0,
                                  hidden_tag_floor=1, owner_lost_floor=1,
                                  owner_only_late_floor=1, owner_rule_late_floor=0,
                                  constant_rule_shortcut_error=2).items():
            self.assertAlmostEqual(result[key], expected)


class EventReadTest(unittest.TestCase):
    def replacement(self):
        from aram_chain import Chain, COGNITION_PROFILE, Generation, Policy
        from training.aram_v2_author import COMMANDS
        from experiments.local_heart.event_read import revision
        # Existing test_chain_successor replacement, no new history material.
        chain = Chain(":memory:", policy=Policy(profile=COGNITION_PROFILE, commands=COMMANDS))
        self.addCleanup(chain.close)
        chain.seed_cognition(h=0, v=0, self_text="특성 A와 B")
        self.assertIsNone(revision(chain.inspect()))
        chain.submit(chain.prepare(), Generation("@self\n특성 A와 C\n\n@carry\n고친 생각", True))
        return chain.inspect()

    def test_writer_and_predecessor(self):
        from experiments.local_heart.event_read import revision
        state = self.replacement()
        self.assertEqual(revision(state), ("특성 A와 B", "특성 A와 C"))
        old = next(o for o in state["objects"].values()
                   if o["kind"] == "self_document" and not o["active"])
        old["version"] += 1
        with self.assertRaises(ValueError):
            revision(state)

    @unittest.skipUnless(ml, "CPU dependencies required")
    def test_existing_event_read(self):
        import torch
        from transformers import Qwen3Config, Qwen3ForCausalLM
        from experiments.local_heart.event_read import revision, read_change
        pair = revision(self.replacement())
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(4700)
            model = Qwen3ForCausalLM(Qwen3Config(vocab_size=257, hidden_size=32,
                intermediate_size=64, num_hidden_layers=2, num_attention_heads=2,
                num_key_value_heads=1, head_dim=16)).eval()
        def encode(body):
            return [*body.encode(), 256]
        delta = read_change(model, encode, pair)
        self.assertEqual(tuple(delta.shape), (2, 64))
        self.assertTrue(torch.isfinite(delta).all() and delta.norm() > 0)
        torch.testing.assert_close(delta, -read_change(model, encode, pair[::-1]))
        self.assertFalse(any(m._forward_pre_hooks for m in model.modules()))
        with self.assertRaises(ValueError):
            read_change(model, lambda s: s.encode(), pair)
