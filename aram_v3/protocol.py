"""One model stream, one verified action boundary; ordinary output remains free text."""
from dataclasses import dataclass, field
import re

MARK = re.compile(r"〔지금[:：]\s*([^〔〕\n]{1,180})〕")
# Only strip the runtime's reserved timestamp suffix from visible text.
TIME_SUFFIX = re.compile(r"\s*\((?:\d{4}-)?\d{1,2}[-/]\d{1,2} \d{2}:\d{2}(?::\d{2})?\)\s*$")


@dataclass(frozen=True)
class Action:
    name: str
    args: dict = field(default_factory=dict)
    text: str = ""
    thinking: str = ""
    status: str = ""
    stats: dict = field(default_factory=dict)
    call: dict | None = None
    error: str = ""


# name: (description, required properties)
SPECS = {
    "stay_silent": ("말하지 않고 이번 활동을 끝낸다.", {}),
    "think_more": ("필요하면 미결 사항이나 다음 사고 단서를 남기고 계속한다.", {"progress":("string",800)}),
    "enable_reasoning": ("이번 사고를 thinking 모드로 이어간다.", {}),
    "search_memory": ("노트와 실제 대화에서 검색한다.", {"keyword":("string",120)}),
    "recent_notes": ("최근 메모를 읽는다.", {}),
    "read_memory": ("기억 ID의 원문을 지정 문자 위치부터 읽는다.", {"id":("integer",2**53-1),"offset":("integer",2**31-1)}),
    "write_note": ("기억할 내용을 기록한다.", {"content":("string",1000)}),
    "revise_note": ("기존 내 노트를 정정하고 이력을 남긴다.", {"id":("integer",2**53-1),"content":("string",1000),"reason":("string",200)}),
    "edit_slot": ("항상 기억할 칸 1~5 중 하나를 고친다. 빈 문자열로 비울 수 있다.", {"slot":("integer",5),"content":("string",200),"reason":("string",200)}),
    "defer": ("미결 사항을 남기고 몇 초 뒤 스스로 재개한다.", {"progress":("string",800),"seconds":("integer",86400)}),
    "learn_from": ("실제 실패 기록이나 외부 피드백 ID에서 적용 조건과 잠정 교훈을 기록한다.", {"id":("integer",2**53-1),"when":("string",120),"lesson":("string",350),"replace":("integer",2**53-1)}),
}


def schemas():
    result = []
    for name,(desc,fields) in SPECS.items():
        props = {k: {"type":typ, **({"maxLength":bound} if typ=="string" else
                                    {"minimum":0 if k=="offset" else 1,"maximum":bound})}
                 for k,(typ,bound) in fields.items()}
        required = [k for k in fields if (name,k) not in (("think_more","progress"),("learn_from","replace"))]
        result.append({"type":"function","function":{"name":name,"description":desc,
                       "parameters":{"type":"object","properties":props,"required":required,"additionalProperties":False}}})
    return result


def validate(name,args):
    if name not in SPECS or not isinstance(args,dict):
        raise ValueError("등록되지 않은 행동")
    fields = SPECS[name][1]
    if name=="think_more":
        args = {"progress":"",**args}
    if name=="learn_from" and "replace" not in args:
        fields={k:v for k,v in fields.items() if k!="replace"}
    if set(args)!=set(fields):
        raise ValueError("인자 불일치")
    for k,(typ,bound) in fields.items():
        v = args[k]
        if typ=="integer":
            if type(v) is not int or not (0 if k=="offset" else 1)<=v<=bound:
                raise ValueError(k)
        elif not isinstance(v,str) or len(v)>bound or (not v.strip() and
                (name,k) not in (("edit_slot","content"),("think_more","progress"))):
            raise ValueError(k)
    return args
