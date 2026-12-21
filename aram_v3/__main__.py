"""Run with python -m aram_v3 from the repository root."""
import argparse
from pathlib import Path
from queue import Queue, Empty
from threading import Thread
import sqlite3
from urllib.error import URLError

from . import Engine
from .ollama import Ollama, MODEL


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=Path.home()/".aram"/"sandbox-v3.sqlite")
    parser.add_argument("--think", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    client = Ollama(think=args.think, notify=lambda s: print("[상태]",s))
    caps = client.check()
    print(MODEL, caps)
    if args.check:
        return
    args.db.parent.mkdir(parents=True,exist_ok=True)
    engine = Engine(args.db,continuous=True)
    print(args.db, "실험용 | /status /stats /pause /resume /continuous on|off /refill /quit")
    queue = Queue()

    def reader():
        while True:
            try:
                line = input()
            except EOFError:
                line = "/quit"
            queue.put(line)
            if line == "/quit":
                return

    def wait(timeout):
        try:
            line = queue.get(timeout=timeout)
        except Empty:
            return True
        while True:
            if line == "/quit":
                return False
            if line == "/stats":
                print(next(engine.exchanges(),{}).get("stats",{}))
            elif line.startswith("/"):
                try:
                    print(engine.command(line) or engine.state["mode"])
                except ValueError:
                    print("알 수 없는 명령")
            elif line.strip():
                engine.send(line)
            try:
                line = queue.get_nowait()
            except Empty:
                return True

    def observe(timeout):
        if timeout == 0:
            mode = engine.state["mode"]
            if mode == "rest":
                last = engine.db.execute("select kind,body from events where kind in ('silent','say') order by id desc limit 1").fetchone()
                print(last[1] if last[0]=="say" else "[침묵]")
            elif mode != "ready":
                print("[실행 상태]",mode)
        return wait(timeout)

    Thread(target=reader,daemon=True).start()
    try:
        engine.drive(client,observe)
    finally:
        engine.db.close()


if __name__=="__main__":
    try:
        main()
    except (ConnectionError, URLError):
        raise SystemExit("Ollama 연결 실패. 로컬 서버 127.0.0.1:11434를 확인해줘.")
    except (RuntimeError, OSError, OverflowError, ValueError, sqlite3.Error) as e:
        raise SystemExit(str(e))
