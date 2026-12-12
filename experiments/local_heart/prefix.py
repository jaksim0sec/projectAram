"""Count reusable prompt IDs without decoding, changing the template or loading weights."""
from pathlib import Path
from training.aram_v2_author import draft
from training.aram_v2_production import load, load_production_adapter
from aram_chain.model import KANANA_REPOSITORY, KANANA_REFERENCE_REVISION


def inputs(adapter):
    source = load(Path(__file__).resolve().parents[2]/"data/candidates/cognition-v1/A1.json")
    report = draft(source,adapter)
    return [r["input_tokens"] for r in report["evidence"]]


def count(prompts):
    previous = []
    result = []
    for ids in prompts:
        shared = 0
        for old,new in zip(previous,ids[:-1]):
            if old!=new:
                break
            shared += 1
        result.append([len(ids),shared])
        previous = ids
    return result


if __name__=="__main__":
    from huggingface_hub import snapshot_download
    from training.aram_v2_production import TOKENIZER_FILES
    path = snapshot_download(KANANA_REPOSITORY,revision=KANANA_REFERENCE_REVISION,
                             allow_patterns=list(TOKENIZER_FILES))
    adapter = load_production_adapter(path)
    from .probe import contrast_inputs
    contrasts = contrast_inputs(adapter)
    assert len(set(tuple(x) for x in contrasts))==4
    rows = count(inputs(adapter))
    assert len(rows)==4 and all(0<n<length for length,n in rows[1:])
    print("A1_PREFIX_IDS",rows)
    import sys
    if "--tiny-transport" in sys.argv:
        from .transport_probe import tiny
        tiny(adapter)
