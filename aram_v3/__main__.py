"""Windows-friendly local console; inputs are durable even while generating."""
import argparse
import json
import sqlite3
from pathlib import Path
from queue import Queue, Empty
from threading import Thread
from urllib.error import URLError

from .runtime import Engine
from .ollama import Ollama, MODEL


def main():
    parser=argparse.ArgumentParser(description="Aram V3 local research harness")
    parser.add_argument("--db",type=Path,default=Path.home()/".aram"/"sandbox-v3.sqlite")
    parser.add_argument("--model",default=MODEL)
    parser.add_argument("--ctx",type=int,default=8192)
    parser.add_argument("--history",type=int,default=3500)
    parser.add_argument("--threads",type=int,default=6)
    parser.add_argument("--budget",type=int,default=2000)
    parser.add_argument("--step-tokens",type=int,default=512)
    parser.add_argument("--bounded",action="store_true")
    parser.add_argument("--keep-think",action="store_true")
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--audit",action="store_true")
    args=parser.parse_args()
    import sys
    for out in (sys.stdout,sys.stderr):
        if hasattr(out,"reconfigure"):
            out.reconfigure(errors="replace")
    if args.audit:
        from .audit import report
        print(json.dumps(report(args.db),ensure_ascii=False,indent=2))
        return
    client=Ollama(model=args.model,window=args.ctx,threads=args.threads)
    caps=client.check()
    print(args.model,caps)
    if args.check:
        return
    args.db.parent.mkdir(parents=True,exist_ok=True)
    def notify(event):
        kind=event["kind"]
        if kind=="say":
            print("\n아람 >",event["text"],flush=True)
        elif kind=="status":
            print("[상태]",event["text"],flush=True)
        elif kind=="silent":
            print("[침묵]",flush=True)
        elif kind=="error":
            print("[오류]",event["text"],flush=True)
        elif kind=="boundary" and event["mode"]!="ready":
            print("[실행 상태]",event["mode"],flush=True)
    engine=Engine(args.db,model=client,continuous=not args.bounded,budget=args.budget,
                  window=args.ctx,history=args.history,step_tokens=args.step_tokens,
                  keep_think=args.keep_think,notify=notify)
    print(args.db,"| /status /stats /pause /resume /refill /budget N /continuous on|off "
          "/keep_think on|off /reasoning on|off /experience on|off /feedback 내용 /memory 검색어 /notes /slots /threads /context /quit")
    queue=Queue()

    def reader():
        while True:
            try:
                line=input()
            except EOFError:
                line="/quit"
            if line.startswith("/"):
                queue.put(line)
                if line=="/quit":
                    return
            elif line.strip():
                try:
                    engine.send(line)
                    queue.put(None)
                except (RuntimeError,sqlite3.Error) as exc:
                    print("[입력 저장 실패]",exc,flush=True)

    def wait(timeout):
        try:
            line=queue.get(timeout=timeout)
        except Empty:
            return True
        while True:
            if line=="/quit":
                return False
            if line:
                try:
                    value=engine.command(line)
                    print(json.dumps(value,ensure_ascii=False) if isinstance(value,(dict,list)) else value,flush=True)
                except (ValueError,RuntimeError) as exc:
                    print("[명령 오류]",exc,flush=True)
            try:
                line=queue.get_nowait()
            except Empty:
                return True

    Thread(target=reader,daemon=True).start()
    try:
        engine.drive(wait)
    except KeyboardInterrupt:
        print("\n중단됨. 기록은 유지됨.")
    finally:
        engine.sleep()


if __name__=="__main__":
    try:
        main()
    except (RuntimeError,OSError,ValueError,sqlite3.Error,URLError) as exc:
        raise SystemExit(str(exc))
