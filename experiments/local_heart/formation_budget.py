"""Planning arithmetic only. No examples, model, optimizer or release path."""
import json
from collections import Counter

from aram_chain.model import KANANA_REFERENCE_REVISION
from aram_runtime.protocol_sft import SAVE_STEPS, KEEP_CHECKPOINTS
from training.aram_v2_author import orders

FAMILIES = ("T01", "T17", "T29")
# Pinned A1 replay at 48a66ea. Includes EOS. These are lengths, not training rows.
A1 = ((609, 660), (685, 754), (693, 755), (696, 753))


def schedule(rows):
    """Prefer few saves and a complete pass. Never add repeats silently."""
    if type(rows) is not int or rows < 1:
        raise ValueError("expected positive reviewed train row count")
    for steps in range(10, rows + 1):
        if steps % SAVE_STEPS == 0 and rows % steps == 0 and rows // steps <= 8:
            return {"steps": steps, "accum": rows // steps, "saves": steps // SAVE_STEPS}
    return None


def budget():
    if KANANA_REFERENCE_REVISION != "6a5d7889964c4c590299d16e309eabab1f73f8a9":
        raise ValueError("recheck base configuration and tokenizer reference")
    pilot = orders("pilot")
    selected = [pilot[f + suffix] for f in FAMILIES for suffix in "ABCDE"]
    if any(row["family"] != row["id"][:3] for row in selected):
        raise ValueError("family assignment changed")
    # Shared FP16 base, tied embeddings. Q/K norms plus two block RMS norms.
    h, ff, q, kv, layers, rank = 2560, 8192, 4096, 1024, 32, 16
    projections = [(h, q), (h, kv), (h, kv), (q, h), (h, ff), (h, ff), (ff, h)]
    base = 128256*h + h + layers*(sum(i*o for i, o in projections) + 2*h + 2*128)
    params = rank*layers*sum(i+o for i, o in projections)
    rows = 4*len(selected)
    plan = schedule(rows)
    if plan is None:
        raise ValueError("no exact schedule")
    mib = params*4/2**20
    positions = sum(n for _, n in A1)*len(selected)
    return dict(families=FAMILIES, histories=len(selected),
                flows=Counter(r["flow"] for r in selected),
                links=sum(r["link_required"] for r in selected),
                paired_arms=Counter(r["match"]["axis"] for r in selected if r["match"]),
                projected_rows=rows, schedule=plan, train_positions=positions,
                loss_positions=sum(n-p for p, n in A1)*len(selected),
                validation_positions_per_pass=sum(n for _, n in A1)*5,
                base_params=base, adapter_params=params,
                static_GiB=(base*2+params*16)/2**30,
                adapter_MiB=mib, checkpoint_MiB=3*mib,
                retained_MiB=(3*min(KEEP_CHECKPOINTS, plan["saves"])+1)*mib,
                train_seconds_at_positions_per_second={v:round(positions/v, 1)
                                                       for v in (40, 80, 160)},
                training_authorized=False)


if __name__ == "__main__":
    print(json.dumps(budget(), indent=2))
