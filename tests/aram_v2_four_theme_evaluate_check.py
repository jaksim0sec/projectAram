"""CPU controls for the open free-rollout harness, not learned-model results."""
import json
import tempfile
from pathlib import Path
from aram_chain import Generation
from aram_runtime import protocol_sft as durable
from training import aram_v2_four_theme_evaluate as evaluate
from training import aram_v2_production as production

def run(output,snapshot):
    tokenizer=production.load_production_adapter(snapshot)
    source=evaluate.cases()
    assert len(source)==5 and sum(len(c["inputs"]) for c in source)==16
    assert all(set(c)=={"id","seed","inputs","rubric"} for c in source)
    class Script:
        def __init__(self,outputs):
            self.outputs=iter(outputs)
            self.inputs=[]
        def encode(self,messages):
            return tokenizer.encode(messages)
        def generate(self,messages):
            self.inputs.append(messages)
            return next(self.outputs)
    # Deliberately different from reference targets, to detect teacher forcing.
    a=Script([Generation("@carry\n이번에는 연습용 이어짐 표식.",True),
              Generation("@carry\n두 번째 독립 표식.",True),
              Generation("@carry\n세 번째 독립 표식.",True)])
    record=evaluate.rollout(source[0],a)
    assert record["committed"]==3 and record["unattempted"]==0
    assert "이번에는 연습용 이어짐 표식." in a.inputs[1][1]["content"]
    assert "두 번째 독립 표식." in a.inputs[2][1]["content"]
    assert all("rubric" not in m["content"] for ms in a.inputs for m in ms)
    rejected=evaluate.rollout(source[0],Script([Generation("@carry\n미완성",False)]))
    assert rejected["committed"]==0 and rejected["attempted"]==1
    assert rejected["unattempted"]==2 and rejected["stop"]=="runtime_rejection"
    with tempfile.TemporaryDirectory() as t:
        root=Path(t); identity={"fixture":"temporary CPU control"}
        for mode in evaluate.MODES:
            folder=root/mode;folder.mkdir()
            for c in source:
                script=Script([Generation("@carry\n테스트 전용 사고 표식.",True) for _ in c["inputs"]])
                r=evaluate.rollout(c,script)
                durable.atomic_json(folder/(c["id"]+".json"),dict(r,identity=identity,mode=mode))
        result=evaluate.compare(root,identity,source)
        assert all(result["counts"][m]["committed"]==16 for m in evaluate.MODES)
        assert result["semantic_acceptance"].startswith("NOT SCORED")
        assert len(result["pairs"])==5
    print("FOUR_THEME_FREE_ROLLOUT_CONTROL_PASS",json.dumps({"cases":5,"calls_per_mode":16,
          "own_generated_carry":"PASS","incomplete_generation_rejected":"PASS",
          "paired_observation":"PASS","actual_model_generation":"NOT RUN"}),flush=True)
