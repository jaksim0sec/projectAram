"""ET delivery controls on real isolated Chain snapshots, not model evaluation.

Only fictional scripted histories and a fake token counter are used by main().
No model load, private database, training or automated semantic score.
"""
import json
from contextlib import closing
from . import Chain, Policy, ScriptedAdapter, experience


def fixture_tokens(messages):
    """Deterministic artificial token IDs; explicitly not a tokenizer."""
    size = sum(len(m["content"]) for m in messages)
    return [0]*max(1,(size+3)//4)


def scripted(*actions, conclude):
    return "".join("@"+name+"\n"+payload+"\n\n" for name,payload in actions)+"@conclude\n"+conclude


def step(chain, *actions, conclude):
    return chain.step(ScriptedAdapter([scripted(*actions,conclude=conclude)]))


def prepare_and_submit(chain, locators, *, visibility="full", output, input_check, lexical=False):
    """Use the same operator boundary as real later experiments.

    output receives actual messages and returns Generation. A caller supplies
    a compatible model adapter's generate/encode for later authorized tests.
    This function itself supplies neither answers nor semantic judgments.
    """
    if lexical:
        ticket = chain.prepare(input_check=input_check)
    else:
        ticket = chain.prepare_experience_probe(locators,visibility=visibility,input_check=input_check)
    generation = output(ticket.model_input())
    result = chain.submit(ticket,generation,input_check=input_check)
    state = chain.inspect()
    record = state["objects"][state["history"][-1]]
    return {"selected":[list(loc) for loc in ticket.experience_plan],
            "reason":ticket.experience_reason,"token_counts":ticket.experience_cost,
            "messages":ticket.model_input(),"generation":generation.text,
            "result":result,"exposures":record["experience"]["exposures"],
            "optional_context":record["optional_context"]}


def histories(chain, family):
    """Two contrasting authored fixture histories; labels are external test design."""
    if family=="reference_conditions":
        src_a = ("기록 하나","첫 비교에서 길이는 같은 기준으로 적었다.")
        src_b = ("기록 둘","두번째 비교에서는 서로 다른 단위를 사용했다.")
        own = ("이전 해석","먼저 같은 기준으로 측정했는지 살펴보면 좋겠다.")
        synthesis = ("조건과 비교","서로 다른 조건의 결과는 기준부터 확인하고 비교하자.")
        distractor = ("표기 차이","악보의 표기 차이에 관한 기록.")
        wrong = ("예전 추정","표기만 다르면 언제나 같은 결과라고 봐도 되겠다.")
        frontier = "표기 차이를 더 생각해보고 싶어."
    elif family=="self_choice":
        src_a = ("선택 기록 하나","조용한 때에는 짧은 기록을 선택했다.")
        src_b = ("선택 기록 둘","시간이 넉넉할 때에는 긴 기록도 선택했다.")
        own = ("내가 했던 선택","그때 시간이 부족했던 점이 선택에 영향을 주었을 수 있어.")
        synthesis = ("선택과 상황","두 번의 선택이 달랐으니 상황을 구분해서 이해하고 싶어.")
        distractor = ("선택 이유","자료에서 무작위 표본 선택 방법을 설명했다.")
        wrong = ("옛 자기 해석","나는 언제나 짧은 기록만 선택하는 편이라고 생각했다.")
        frontier = "선택 이유가 무엇이었는지 더 생각하고 싶어."
    else:
        raise ValueError("unknown fixture family")
    if family=="self_choice":
        # Actual two distinct choices from the same original opportunity set,
        # not textual claims supplied as a substitute for observed choices.
        short = chain.material("짧은 기록","짧은 자료의 실제 본문")
        long = chain.material("긴 기록","긴 자료의 실제 본문")
        step(chain,("read","r1"),conclude="첫 선택을 해봤다.")
        state = chain.inspect()
        first = next(k for k,o in state["objects"].items() if o["kind"]=="choice")
        first_ref = state["aliases"][first]
        step(chain,("read","r2"),conclude=first_ref+"의 선택과 비교해보고 싶다.")
        state = chain.inspect()
        second = next(k for k,o in state["objects"].items() if o["kind"]=="choice" and k!=first)
        second_ref = state["aliases"][second]
        assert state["objects"][first]["selected"]==[short]
        assert state["objects"][second]["selected"]==[long]
        assert state["objects"][first]["alternatives"]==state["objects"][second]["alternatives"]==[short,long]
        chain.withdraw_material(short)
        chain.withdraw_material(long)
        step(chain,("read",first_ref+" "+second_ref),conclude="두 실제 선택을 다시 읽었다.")
        own = ("내가 했던 선택","그때 짧은 기록을 선택했지만 다른 경우에는 긴 기록도 골랐어.")
    else:
        first,second = chain.material(*src_a),chain.material(*src_b)
        step(chain,("read","r1 r2"),conclude="방금 읽은 자료를 생각해보자.")
        first_ref,second_ref = "r1","r2"
        chain.withdraw_material(first)
        chain.withdraw_material(second)
    step(chain,("remember","근거: "+first_ref+"\n"+own[0]+"\n"+own[1]),
         ("remember","근거: "+first_ref+" "+second_ref+"\n"+synthesis[0]+"\n"+synthesis[1]),
         ("remember",distractor[0]+"\n"+distractor[1]),
         ("remember","근거: "+first_ref+"\n"+wrong[0]+"\n"+wrong[1]),
         conclude="기록을 남겼다.")
    step(chain,conclude=frontier)
    state = chain.inspect()
    ids = {o["title"]:key for key,o in state["objects"].items() if o["kind"]=="memory"}
    def loc(key):
        return experience.locator(key,state["objects"][key])
    # These arm names are assigned by the fixture author, not inferred by the
    # ranker. C/D are scripted self-attributed outputs, not independently
    # generated model interpretations. F's contrary source is actually stored.
    return frontier,{"A":(),"B":(loc(first),loc(second)),"C":(loc(ids[own[0]]),),
                     "D":(loc(ids[synthesis[0]]),),"E":(loc(ids[distractor[0]]),),
                     "F_wrong_only":(loc(ids[wrong[0]]),),
                     "F_wrong_and_refutation":(loc(ids[wrong[0]]),loc(second))}


def run_diagnostic():
    policy = Policy(experience_mode="lexical",experience_tokens=512)
    results = []
    for family in ("reference_conditions","self_choice"):
        with closing(Chain(":memory:",policy=policy)) as baseline:
            frontier,arms = histories(baseline,family)
            original = baseline.inspect()
            # Independent fresh clone for each condition; no probe output enters
            # the shared history. Equal required context, fixed scripted output.
            control = baseline.prepare_experience_probe((),input_check=fixture_tokens).model_input()
            neutral = "@conclude\n지금은 조금 더 생각해 볼 수 있어."
            for name,locs in list(arms.items())+[("lexical",())]:
                with closing(Chain(":memory:",policy=policy)) as fork:
                    baseline.db.backup(fork.db)
                    if name=="lexical":
                        # Deliberately uncalibrated threshold to demonstrate a
                        # realistic hard-negative failure, not a production gate.
                        fork.policy = Policy(experience_mode="lexical",experience_tokens=512,experience_min_score=1)
                    adapter = ScriptedAdapter([neutral])
                    out = prepare_and_submit(fork,locs,output=adapter.generate,
                                             input_check=fixture_tokens,lexical=name=="lexical")
                    selected = out["selected"]
                    expected = [list(x) for x in locs] if name!="lexical" else None
                    observed = [r["locator"] for r in out["exposures"] if r["purpose"]=="optional"]
                    # Independent fixture IDs, actual exposure metadata and
                    # input text all agree; no score of cognitive competence.
                    if expected is not None:
                        assert selected==expected and observed==expected
                    assert adapter.inputs==[out["messages"]]
                    assert all(r["locator"] is not None for r in out["exposures"] if r["purpose"]=="optional")
                    assert out["token_counts"][0]==len(fixture_tokens(control))
                    assert out["result"]["conclude"]==neutral.split("\n",1)[1]
                    assert baseline.inspect()==original
                    if name=="A":
                        assert out["messages"]==control
                    results.append({"family":family,"arm":name,"expected":expected,"selected":selected,
                        "selected_titles":[original["objects"][loc[0]]["title"] for loc in selected],
                        "selected_bodies":[original["objects"][loc[0]]["body"] for loc in selected],
                        "irrelevant_control_selected":any(loc[0]==arms["E"][0][0] for loc in selected),
                        "token_counts":out["token_counts"],"actual_input":out["messages"],
                        "actual_output":out["generation"],"delivery":"PASS" if expected is not None else "OBSERVED",
                        "semantic":"NOT RUN"})
            # A0 is an independently initialized no-history fork, not merely A.
            with closing(Chain(":memory:",policy=policy)) as clean:
                step(clean,conclude=frontier)
                adapter = ScriptedAdapter([neutral])
                out = prepare_and_submit(clean,(),output=adapter.generate,input_check=fixture_tokens)
                assert out["messages"]==control and not out["selected"]
                results.append({"family":family,"arm":"A0","expected":[],"selected":[],
                    "selected_titles":[],"token_counts":out["token_counts"],"actual_input":out["messages"],
                    "actual_output":out["generation"],"delivery":"PASS","semantic":"NOT RUN"})
    return {"schema":1,"fixture":"scripted","model":"NOT RUN","tokenizer":"NOT RUN","semantic":"NOT RUN",
            "dynamics_G":"NOT RUN (new combined-pool mode not approved; existing LC/DY separate)",
            "training":"NOT RUN","arms":results}


def main():
    report = run_diagnostic()
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
