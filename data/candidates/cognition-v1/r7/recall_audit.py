"""Independent source-derived retrieval oracle, NOT a Chain/SQLite/tokenizer replay.
Pinned sources ef018c442af36cd4380a1a2522e5367c33e77212, aram_chain/successor.py and __init__.py.
This does not use projected retrieval to select or rank notes.
"""
from pathlib import Path
from collections import Counter
import json, math, unicodedata, re, hashlib
ROOT=Path(__file__).resolve().parent
D=ROOT/'A-Y_R7_candidate.json'; T=ROOT/'A-Y_R7_expected_trace.json'
def norm(value):
    return ''.join(c for c in unicodedata.normalize('NFKC',value).casefold() if not c.isspace() and unicodedata.category(c)[0] not in 'PZ')
def grams(value): return {value[i:i+2] for i in range(len(value)-1)}
def match(cue,cg,text,tg):
    if cue in text:return 1
    overlap=len(cg&tg)
    return overlap/len(cg) if overlap>=2 and 4*overlap>=3*len(cg) else 0
EMPHASIS=re.compile(r'(?<![\\*])\*\*([^*\n]+)\*\*(?!\*)')
def cues_from(lines):
    cues={}; fenced=False
    for raw in lines:
        line=raw.lstrip()
        if line.startswith('```'): fenced=not fenced
        elif not fenced and not line.startswith('>'):
            for plain in line.split('`')[::2]:
                for m in EMPHASIS.finditer(plain):
                    cue=norm(m[1]);
                    if cue:cues[cue]=None
    return list(cues)
def parse(raw):
    # Exact blank-line separation, escaped empty lines, and cue exclusion for command payloads.
    lines=raw.split('\n');i=0;natural=[];actions=[];q=[];carry=[];seen=False
    while i<len(lines):
        line=lines[i];i+=1
        if line=='@carry':seen=True
        elif line.startswith('q:'):q.append(float(line[2:]))
        elif line.startswith('@'):
            payload=[]
            while i<len(lines) and lines[i]:
                s=lines[i];i+=1;payload.append('' if s==r'\n' else s[1:] if s.startswith(('\\@','\\\\','\\q:')) else s)
            if i<len(lines):i+=1
            actions.append((line[1:],'\n'.join(payload)))
        else:
            if seen:carry.append(line)
            if line.strip():natural.append(line[1:] if line.startswith(('\\q:','\\@','\\\\')) else line)
    return natural,actions,q,'\n'.join(carry).strip('\n')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run():
    data=json.loads(D.read_text());expected=json.loads(T.read_text()); rows=[];mismatches=[]; stats=Counter();rate=math.log(2)/4
    for hist,ref in zip(data['histories'],expected['histories'],strict=True):
        assert hist['id']==ref['id'];hid=hist['id'];seed=hist['seed'];notes=list(seed['notes']);self_text=seed['self_text'];prev=seed['previous'];h=seed['h'];goal=h+seed['v']/rate;v=seed['v'];history=[]
        for i,(t,e) in enumerate(zip(hist['turns'],ref['rows'],strict=True),1):
            stats['calls']+=1;stats[t['purpose']]+=1
            chosen=[];fresh=[];ranked=[];prior=history[-1] if history else None
            quota=None
            if prior:
                held=prior['slots'];writes=list(reversed(prior['writes'])); existing=set(writes+held)
                cues=prior['normalized_cues'];cue_grams={c:grams(c) for c in cues}; exposures=Counter(n for p in history[-12:] for n in p['visible'])
                for idx,b in enumerate(notes,1):
                    if idx in existing or not cues:continue
                    # All seed/write titles equal body[:80], so no independent title match.
                    text=norm(b);tg=grams(text);scores={cue:match(cue,cg,text,tg) for cue,cg in cue_grams.items()};score=max(scores.values())
                    if score:
                        ranked.append((-score,exposures[idx],-idx,idx,frozenset(c for c,s in scores.items() if s==score)))
                quota=min(7-len(writes),math.floor(3.5-h));pending=sorted(ranked);covered=set()
                while pending and len(fresh)<quota:
                    best=min(pending,key=lambda r:(r[0],-len(r[4]-covered),r[1],r[2]));pending.remove(best);fresh.append(best[3]);covered.update(best[4])
                chosen=list(dict.fromkeys(writes+sorted(fresh,reverse=True)+held))[:7]
            # Bound char-only exposure safely. Any state with all selected bodies + conservative
            # 16 chars per alias+separator <=700 fits the source's optional character cap.
            # Actual alias sizes and token cap still require Chain/adapter.
            upper=sum(len(notes[n-1])+16 for n in chosen)
            assert upper<=700,(hid,i,upper)
            visible=chosen.copy();natural,actions,q,carry=parse(t['output']);cues=cues_from(natural)
            record={'history':hid,'turn':i,'purpose':t['purpose'],'slots':chosen,'visible':visible,'normalized_cues':cues,'fresh':fresh,'quota':quota,'ranked_candidates':[{'note':r[3],'score':-r[0],'exposures':r[1],'hits':sorted(r[4])} for r in sorted(ranked)],'char_bound':upper,'writes':[],'checks':{}}
            for name,actual,exp in [('slots',chosen,e['slots']),('visible',visible,e['memory_ids']),('cues',cues,[norm(c) for c in e['cues']]),('previous',prev,e['previous']),('self',self_text,e['self_before']),('carry',carry,e['carry']),('H',math.isclose(h,e['H'],abs_tol=1e-12),True),('V',math.isclose(v,e['V'],abs_tol=1e-12),True),('actions',[list(a) for a in actions],e['actions'])]:
                ok=actual==exp;record['checks'][name]=ok
                if not ok:mismatches.append({'history':hid,'turn':i,'check':name,'actual':actual,'expected':exp})
            for name,b in actions:
                if name=='note':notes.append(b);record['writes'].append(len(notes))
                elif name=='self':self_text=b
            if prior and prior['normalized_cues']:stats['recall_opportunities']+=1
            if fresh:stats['calls_with_fresh_recall']+=1
            if visible:stats['calls_with_visible_notes']+=1
            stats['max_optional_char_upper_bound']=max(stats['max_optional_char_upper_bound'],upper)
            stats['max_slots']=max(stats['max_slots'],len(chosen))
            prev=carry;h=goal+(h-goal)*2**(-1/4)
            for value in q:goal=max(-1,min(1,goal+.8*value))
            v=(goal-h)*rate;history.append(record);rows.append(record)
    report={'scope':'Independent source-derived character-budget recall oracle; not SQLite or native tokenizer. Relative note order used for monotonic runtime object IDs. No new/resume or explicit search/read/ask cases in candidate.','source_commit':'ef018c442af36cd4380a1a2522e5367c33e77212','candidate_sha256':sha(D),'comparison_trace_sha256':sha(T),'summary':dict(stats),'mismatches':mismatches,'rows':rows,'actual_sqlite':'NOT RUN','actual_tokenizer':'NOT RUN','training_authorized':False}
    (ROOT/'recall_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='rows'},ensure_ascii=False,indent=2))
if __name__=='__main__':run()
