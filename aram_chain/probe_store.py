"""Durable per-case evidence store for explicitly invoked validation runs."""
import json
import os
from pathlib import Path
import time
import uuid
from .experience import digest
from . import require


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def atomic_json(path,payload):
    path=Path(path)
    tmp=path.with_name(path.name+"."+uuid.uuid4().hex+".tmp")
    raw=json.dumps({"sha256":digest(payload),"payload":payload},ensure_ascii=False,
                   sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
    with tmp.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp,path)
    if os.name=="posix":
        fd=os.open(str(path.parent),os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def checked_json(path):
    wrapper=read_json(path)
    require(isinstance(wrapper,dict) and set(wrapper)=={"sha256","payload"}
            and digest(wrapper["payload"])==wrapper["sha256"],"corrupt checkpoint "+str(path))
    return wrapper["payload"]


def verified_root(path,*,long_run=False):
    root=Path(path).expanduser().resolve()
    # Long or GPU runs may not silently use a Colab VM-local directory.
    if long_run:
        require(root.exists() and root.is_dir(),"existing persistent output directory required")
        if Path("/content").exists():
            mount=Path("/content/drive").resolve()
            require(mount.is_mount() and (root==mount or mount in root.parents),
                    "Colab output must be beneath mounted Drive")
        else:
            mounts=[p for p in (root,*root.parents) if p.is_mount()]
            require(bool(mounts),"output must be on a mounted filesystem")
            if os.name=="posix":
                require(any(p!=Path("/") for p in mounts),
                        "long run requires explicit mounted persistent filesystem, not root VM disk")
    else:
        root.mkdir(parents=True,exist_ok=True)
    return root


class Journal:
    """One writer, immutable run identity, checked atomic records and resume."""
    def __init__(self,root,phase,identity,*,resume=False):
        require(phase.isidentifier(),"invalid phase")
        self.path=Path(root)/phase
        self.path.mkdir(parents=True,exist_ok=True)
        self.lock=(self.path/".writer.lock").open("a+b")
        self.rows={}
        try:
            if os.name=="posix":
                import fcntl
                fcntl.flock(self.lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            else:
                import msvcrt
                if self.lock.tell()==0:
                    self.lock.write(b"0");self.lock.flush()
                self.lock.seek(0)
                msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
            header=self.path/"identity.json"
            others=[x for x in self.path.iterdir() if x.name!=".writer.lock"]
            if header.exists():
                require(resume,"existing run requires --resume")
                self._verify(header)
                require(checked_json(header)==identity,"run identity mismatch")
            else:
                require(not others and not resume,"missing identity or nonempty unverified run")
                atomic_json(header,identity)
            # An interrupted write can leave only a temporary; quarantine it
            # without overwriting a complete record. Corrupt complete records
            # abort the run and remain preserved in quarantine.
            for tmp in self.path.glob("*.tmp"):
                self._quarantine(tmp)
            summary=self.path/"summary.json"
            if summary.exists():
                self._verify(summary)
            packet=self.path/"review_packet.json"
            if packet.exists():
                self._verify(packet)
            for file in sorted(self.path.glob("case-*.json")):
                row=self._verify(file)
                require(isinstance(row,dict) and isinstance(row.get("id"),str)
                        and self.case_path(row["id"])==file and row["id"] not in self.rows,
                        "invalid checkpoint case identity")
                self.rows[row["id"]]=row
            if (self.path/"QUARANTINE_BLOCKED").exists():
                raise ValueError("corrupt run quarantined; owner recovery required")
        except BaseException:
            self.close()
            raise
    def _quarantine(self,file):
        dest=self.path/"quarantine"
        dest.mkdir(exist_ok=True)
        os.replace(file,dest/(file.name+"."+uuid.uuid4().hex))
    def _verify(self,file):
        try:
            return checked_json(file)
        except Exception:
            self._quarantine(file)
            marker=self.path/"QUARANTINE_BLOCKED"
            with marker.open("a",encoding="utf-8") as stream:
                stream.write(file.name+"\n")
                stream.flush();os.fsync(stream.fileno())
            raise
    def case_path(self,key):
        return self.path/("case-"+digest(key)+".json")
    def put(self,key,payload):
        require(isinstance(key,str) and key not in self.rows,"duplicate completed case")
        row={"id":key,"data":payload}
        require(not self.case_path(key).exists(),"case already exists outside journal index")
        atomic_json(self.case_path(key),row)
        self.rows[key]=row
    def report(self,summary):
        atomic_json(self.path/"summary.json",summary)
    def close(self):
        if not self.lock.closed:
            self.lock.close()
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.close()
