"""Read-only R7 first25 diagnostic: official Chain SQLite + pinned Kanana tokenizer.
No training, no model weights, no release/export. Run from an existing repo checkout.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

ROOT = Path(__file__).resolve().parent
COMMIT = 'ef018c442af36cd4380a1a2522e5367c33e77212'
REVISION = '6a5d7889964c4c590299d16e309eabab1f73f8a9'
SOURCE_SHA = 'cb1e77722e7ded65021db5224aaef96094a11451793d9aa66f4e22f5f0c3796c'
TRACE_SHA = 'a3d7201f4423e735441f5137155e7c31320e7da996536da0ff6a6a159b0a5f04'

def sha(b): return hashlib.sha256(b).hexdigest()
def save(path, obj):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    tmp.replace(path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, required=True)
    p.add_argument('--output', type=Path, default=ROOT/'first25_actual_report.json')
    p.add_argument('--tokenizer', type=Path, help='Optional already-downloaded pinned snapshot; otherwise fetch tokenizer/config only')
    args=p.parse_args(); repo=args.repo.resolve(); out=args.output.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists(): p.error('Output already exists; choose a fresh --output path')
    raw=(ROOT/'A-Y_R7_candidate.json').read_bytes()
    expected_raw=(ROOT/'A-Y_R7_expected_trace.json').read_bytes()
    report=dict(source_sha256=sha(raw), projected_trace_sha256=sha(expected_raw), expected_commit=COMMIT,
                tokenizer_revision=REVISION, training_authorized=False, actual_training=False,
                scope='authored fixture playback; simulated operator delivery; no model inference',
                passes={'sqlite_runtime': {'status':'NOT RUN'}, 'sqlite_and_native_tokenizer': {'status':'NOT RUN'}}, preflight={}, errors=[])
    save(out,report)
    try:
        if sha(raw)!=SOURCE_SHA: raise ValueError('R7 candidate hash mismatch')
        if sha(expected_raw)!=TRACE_SHA: raise ValueError('R7 expected trace hash mismatch')
        histories=json.loads(raw)['histories']
        expected={h['id']:h['rows'] for h in json.loads(expected_raw)['histories']}
        if len(histories)!=25 or sum(len(h['turns']) for h in histories)!=173 or sum(t['purpose']=='supervised' for h in histories for t in h['turns'])!=159:
            raise ValueError('Unexpected source allocation')
        commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()
        if commit!=COMMIT: raise ValueError(f'Expected pinned repo {COMMIT}, got {commit}; use a separate clean checkout')
        if subprocess.check_output(['git','-C',str(repo),'status','--porcelain','--untracked-files=no'],text=True).strip():
            raise ValueError('Tracked repository changes present; use a clean checkout')
        report['preflight'].update(commit=commit, histories=25, calls=173, supervised=159, context_only=14)
        sys.path.insert(0,str(repo))
        from aram_chain import Chain, Policy, Generation, COGNITION_PROFILE, successor
        commands=successor.note_commands(Policy().commands+('note',))
        report['preflight']['commands']=list(commands)
        def replay(name, adapter=None, trainer=None):
            result={'status':'RUNNING','calls':[],'history_errors':[],'unreached':[]}
            report['passes'][name]=result; save(out,report)
            for h in histories:
                hid=h['id']; turns=h['turns']; projection=expected[hid]
                if len(turns)!=len(projection): raise ValueError('Trace length mismatch: '+hid)
                policy=Policy(profile=COGNITION_PROFILE,commands=commands+ (('ask',) if h.get('answers') is not None else ()))
                check_input=None if adapter is None else adapter.encode
                with tempfile.TemporaryDirectory(prefix='first25-chain-') as td:
                    chain=None; index=0
                    try:
                        chain=Chain(Path(td)/'state.sqlite',policy=policy,answers=h.get('answers'))
                        chain.seed_cognition(**h['seed'])
                        expected_notes=list(h['seed']['notes'])
                        for index,(turn,e) in enumerate(zip(turns,projection),1):
                            row={'history':hid,'turn':index,'purpose':turn['purpose'],'checks':{},'errors':[],'committed':False}
                            result['calls'].append(row)
                            def check(key, actual, exp):
                                ok=actual==exp
                                row['checks'][key]=ok
                                if not ok: row['errors'].append({'check':key,'actual':actual,'expected':exp})
                            try:
                                # Same fixture policy as tests/aram_v2_four_theme_replay.py.
                                # Retire old inputs; acknowledge only actual queued speech.
                                retired=list(chain.inspect()['pending'])
                                for key in retired: chain.acknowledge(key)
                                delivered=[]
                                for item in chain.take_outbox():
                                    if item['status']=='queued':
                                        chain.acknowledge_delivery(item['id']); delivered.append(item['id'])
                                row.update(simulated_ack_users=retired,simulated_ack_speech=delivered)
                                if turn.get('user') is not None: row['user_event_id']=chain.user_event(turn['user'])
                                ticket=chain.prepare(input_check=check_input)
                                messages=ticket.model_input(); before=chain.inspect(); body=messages[1]['content']
                                row['messages']=messages
                                previous=body.split('[Previous Thought]\n',1)[1].split('\n\n[Inception]',1)[0]
                                inception=body.split('[Inception]\n',1)[1].split('\n\n[Self]',1)[0]
                                self_text=body.split('[Self]\n',1)[1].split('\n\n[Memory]',1)[0].split('\n\n[Note 참조]',1)[0]
                                hh,vv=[float(s.split(': ',1)[1]) for s in body.splitlines()[:2]]
                                row.update(H=hh,V=vv)
                                check('incoming_carry',previous,e['previous']);check('self',self_text,e['self_before'])
                                check('H',math.isclose(hh,e['H'],abs_tol=1e-12),True)
                                check('V',math.isclose(vv,e['V'],abs_tol=1e-12),True)
                                check('pending_count',len(before['pending']),int(turn.get('user') is not None))
                                if turn.get('user') is not None: check('input_present',json.dumps(turn['user'],ensure_ascii=False) in inception,True)
                                target=turn['output']; row['target']=target
                                if adapter is not None:
                                    try:
                                        prefix=list(ticket.cognition_tokens)
                                        example=dict(id=f'first25/{hid}/{index}',family=hid,role='cognition',profile=COGNITION_PROFILE,
                                            encoding=successor.ENCODING,commands=list(policy.commands),messages=messages,target=target,
                                            review='fixture_only',replay_sha256=sha(json.dumps([hid,index,messages,target],ensure_ascii=False).encode()))
                                        encoded=trainer.encode(adapter,example,4608,fixture=True)
                                        n=len(prefix); suffix=encoded['input_ids'][n:]
                                        row.update(input_tokens=n,target_tokens=len(suffix),sequence_tokens=len(encoded['input_ids']))
                                        check('token_prefix',encoded['input_ids'][:n],prefix)
                                        check('loss_mask',encoded['labels']==[-100]*n+suffix,True)
                                        check('EOS',suffix[-1],adapter.tokenizer.eos_token_id)
                                        check('exact_roundtrip',adapter.decode_generated(suffix)==Generation(target,True),True)
                                    except Exception as exc:
                                        row['checks']['tokenizer']=False;row['errors'].append({'check':'tokenizer','error':repr(exc)})
                                actual=chain.submit(ticket,Generation(target,True),input_check=check_input,request_id=f'first25/{hid}/{index}')
                                row['committed']=True
                                after=chain.inspect(); event=after['objects'][after['history'][-1]]['cognition']
                                row.update(result=actual,event=event,after=chain.tendency())
                                mem_keys=[k for k,v in event['memory']]
                                mem_bodies=[before['objects'][k]['body'] for k in mem_keys]
                                check('visible_memory',mem_bodies,e['memory'])
                                row['slot_bodies']=[before['objects'][k]['body'] for k,v in event['slots']]
                                check('slot_bodies',row['slot_bodies'],[expected_notes[n-1] for n in e['slots']])
                                mem_text='\n\n'.join(f"{after['aliases'][k]}: {before['objects'][k]['body']}" for k in mem_keys)
                                check('rendered_memory',body.split('[Memory]\n',1)[1],mem_text)
                                check('carry',actual['carry'],e['carry']);check('frontier',after['frontier'],e['carry'])
                                check('cues',event['cues'],e['cues']);check('q',[x['q'] for x in event['q_events']],e['q'])
                                check('actions',[[r['action'],r['request']] for r in actual['receipts']],e['actions'])
                                rate=math.log(2)/4
                                expected_goal=e['H']+e['V']/rate
                                expected_h=expected_goal+(e['H']-expected_goal)*2**(-1/4)
                                for shock in e['q']: expected_goal=max(-1,min(1,expected_goal+.8*shock))
                                check('H_after',math.isclose(row['after']['H'],expected_h,abs_tol=1e-12),True)
                                check('V_after',math.isclose(row['after']['V'],(expected_goal-expected_h)*rate,abs_tol=1e-12),True)
                                check('impact_count',len(event['q_events']),len(turn['impact']))
                                writes=[after['objects'][k]['body'] for k in event['writes']]
                                check('note_writes',writes,[a[1] for a in e['actions'] if a[0]=='note'])
                                expected_notes.extend(a[1] for a in e['actions'] if a[0]=='note')
                                active=[o['body'] for o in after['objects'].values() if o['kind']=='self_document' and o['active']]
                                self_writes=[a[1] for a in e['actions'] if a[0]=='self']
                                check('self_after',active,[self_writes[-1] if self_writes else e['self_before']])
                                check('speech_status',[rec['status'] for rec in actual['receipts'] if rec['action']=='say'],['queued_not_delivered' for a in e['actions'] if a[0]=='say'])
                                check('speech_outbox',[item['text'] for item in chain.take_outbox() if item['status']=='queued'],[a[1] for a in e['actions'] if a[0]=='say'])
                                row['status']='PASS' if all(row['checks'].values()) else 'FAIL'
                            except Exception as exc:
                                row['status']='FAIL';row['errors'].append({'error':repr(exc),'traceback':traceback.format_exc()})
                                # Do not fabricate a successor if the actual call did not commit.
                                if not row['committed']:
                                    result['unreached'].extend({'history':hid,'turn':j} for j in range(index+1,len(turns)+1))
                                    save(out,report);break
                            save(out,report)
                    except Exception as exc:
                        result['history_errors'].append({'history':hid,'turn':index,'error':repr(exc),'traceback':traceback.format_exc()})
                        result['unreached'].extend({'history':hid,'turn':j} for j in range(max(1,index+1),len(turns)+1))
                    finally:
                        if chain is not None: chain.close()
                save(out,report)
            rows=result['calls']; supervised=[r for r in rows if r['purpose']=='supervised']
            result['summary']={'planned':173,'attempted':len(rows),'committed':sum(r['committed'] for r in rows),
                'pass':sum(r.get('status')=='PASS' for r in rows),'fail':sum(r.get('status')=='FAIL' for r in rows),
                'unreached':len(result['unreached']),'supervised_tokenized':sum('target_tokens' in r for r in supervised),
                'supervised_input_tokens':sum(r.get('input_tokens',0) for r in supervised),
                'supervised_target_tokens':sum(r.get('target_tokens',0) for r in supervised),
                'max_sequence_tokens':max((r.get('sequence_tokens',0) for r in rows),default=0)}
            result['status']='PASS' if result['summary']['pass']==173 and not result['history_errors'] else 'FAIL'
            save(out,report)
        replay('sqlite_runtime')
        try:
            from training import aram_v2_exp1 as trainer, aram_v2_production as production
            if trainer.REVISION!=REVISION: raise ValueError('Repository tokenizer revision mismatch')
            report['runtime_fingerprint']=trainer.fingerprint(COGNITION_PROFILE)
            if args.tokenizer is None:
                from huggingface_hub import snapshot_download
                snapshot=Path(snapshot_download(trainer.BASE,revision=REVISION,allow_patterns=list(production.TOKENIZER_FILES)))
            else: snapshot=args.tokenizer.resolve()
            # Official loader verifies all five pinned SHA-256 hashes.
            adapter=production.load_production_adapter(snapshot)
            report['tokenizer_identity']=production.tokenizer_identity()
            replay('sqlite_and_native_tokenizer',adapter,trainer)
        except Exception as exc:
            report['passes'].setdefault('sqlite_and_native_tokenizer',{'status':'NOT RUN'})
            report['errors'].append({'stage':'tokenizer','error':repr(exc),'traceback':traceback.format_exc()})
    except Exception as exc:
        report['errors'].append({'stage':'preflight_or_runtime','error':repr(exc),'traceback':traceback.format_exc()})
    report['status']='PASS' if all(report['passes'].get(k,{}).get('status')=='PASS' for k in ('sqlite_runtime','sqlite_and_native_tokenizer')) and not report['errors'] else 'NOT PASS'
    save(out,report)
    print(json.dumps({'status':report['status'],'passes':{k:v.get('summary',v.get('status')) for k,v in report['passes'].items()},'errors':report['errors'],'report':str(out)},ensure_ascii=False,indent=2))
    return 0 if report['status']=='PASS' else 1

if __name__=='__main__': raise SystemExit(main())
