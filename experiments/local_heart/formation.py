"""Render only the four approved T8 retrospective openings. No model calls."""
import json
from pathlib import Path

from aram_chain import Chain, Policy, COGNITION_PROFILE, successor

SOURCE = Path(__file__).with_name("formation.json")


def histories():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    if data.pop("schema") != "t8-evaluation-only-v1" or set(data) != {"return", "evidence"}:
        raise ValueError("unexpected evaluation file")
    for domain, item in data.items():
        if set(item) != {"self_text", "previous", "rounds", "arms", "frontier"}:
            raise ValueError("unexpected evaluation fields")
        for arm, pattern in item["arms"].items():
            lines = [item["previous"]]
            if domain == "return":
                sound_role, title_role = pattern
                for i, (scene, sound, title, other) in enumerate(item["rounds"]):
                    fields = [f"의성어 ‘{sound}’({sound_role})", f"제목 ‘{title}’({title_role})"]
                    if i in (1, 2):
                        fields.reverse()
                    lines.append(" | ".join([scene, *fields, f"세 번째 후보는 {other}"]))
            else:
                for (show, report, actual), keys in zip(item["rounds"], pattern, strict=True):
                    lines.append(f"{show} | {keys[0]}·{keys[1]} | 둘 다 {report} | 녹취 {actual}")
            lines.append(item["frontier"])
            yield domain, arm, dict(h=0.18, v=0.0, self_text=item["self_text"],
                                    previous="\n".join(lines))


def opening(seed):
    """Start from the operator-supplied frontier with no user event or answers."""
    commands = successor.note_commands(Policy().commands + ("note",))
    chain = Chain(":memory:", policy=Policy(profile=COGNITION_PROFILE, commands=commands))
    try:
        chain.seed_cognition(**seed)
        return chain.prepare().model_input()
    finally:
        chain.close()


if __name__ == "__main__":
    for domain, arm, seed in histories():
        print(domain, arm, opening(seed)[-1]["content"])
