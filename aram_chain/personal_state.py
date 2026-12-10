"""Typed personal-state events and deterministic bounded Korean projection.

The Chain owns transactions, authorization and provenance. No model inference,
memory search, emotion assignment, or external actions are performed here.
"""
import unicodedata
import json

VALUES = {
    "기호": ("긍정", "중립", "부정", "미형성"),
    "관심": ("있음", "없음", "미형성"),
    "소유": ("있음", "없음", "미확인"),
}
FIELDS = ("주체", "관계", "대상", "값")
MAX_ROWS = 8
MAX_CHARS = 900
HEADER = "현재 나의 상태 (내가 형성한 해석; 사실과 권한을 보장하지 않음):"


def norm(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def parse(lines):
    """Return the typed change, not a guessed interpretation of arbitrary text."""
    if len(lines) != len(FIELDS):
        raise ValueError("state requires four fields")
    data = {}
    for field, line in zip(FIELDS, lines):
        prefix = field + ": "
        if not line.startswith(prefix):
            raise ValueError("invalid state field order")
        data[field] = line[len(prefix):]
    subject, relation, target, value = (data[f] for f in FIELDS)
    if (subject not in ("나", "사용자") or relation not in VALUES
            or value not in VALUES[relation] or not 1 <= len(target) <= 64
            or target != target.strip() or not norm(target)
            or any(unicodedata.category(c)[0] == "C" for c in target)
            or (subject == "사용자" and relation != "소유")):
        raise ValueError("invalid personal relation")
    return {"subject": subject, "relation": relation, "target": target,
            "value": value}


def identity(row):
    return row["subject"], row["relation"], norm(row["target"])


def heads(state):
    """Rebuild from surviving immutable events; never maintain a second cache."""
    result = {}
    for key, obj in sorted(state["objects"].items(), key=lambda item: int(item[0])):
        if obj["kind"] == "personal_state":
            row = obj["personal_state_v1"]
            result[identity(row)] = (key, row)
    return result


def sentence(row):
    target = json.dumps(row["target"], ensure_ascii=False)
    value = row["value"]
    if row["subject"] == "사용자":
        return f"사용자 발화에 대한 내 해석: 사용자에게 {target} 소유 {value}."
    relation = row["relation"]
    if relation == "기호":
        suffix = {"긍정":"좋아한다.", "중립":"좋지도 싫지도 않다.",
                  "부정":"좋아하지 않는다.", "미형성":"아직 기호가 형성되지 않았다."}[value]
        return f"나는 {target}에 대해 {suffix}"
    if relation == "관심":
        suffix = {"있음":"관심이 있다.", "없음":"관심이 없다.",
                  "미형성":"아직 관심 여부가 정해지지 않았다."}[value]
        return f"나는 {target}에 {suffix}"
    suffix = {"있음":"내 소유로 인식한다.", "없음":"내 소유가 아니라고 인식한다.",
              "미확인":"내 소유인지 아직 확인하지 못했다."}[value]
    return f"나는 {target}을 {suffix}"


def project(state, char_budget=MAX_CHARS):
    """Automatic bounded projection, independent of an explicit recall action."""
    cues = norm(" ".join([state["frontier"]] +
                        [state["objects"][k]["body"] for k in state["pending"]]))
    candidates = sorted(heads(state).values(),
                        key=lambda pair: (norm(pair[1]["target"]) in cues, int(pair[0])),
                        reverse=True)
    result = []
    used = len(HEADER)
    for key, row in candidates:
        line = sentence(row)
        if len(result) >= MAX_ROWS:
            break
        if used + 1 + len(line) > min(MAX_CHARS, char_budget):
            continue
        result.append((key, line))
        used += 1 + len(line)
    return result
