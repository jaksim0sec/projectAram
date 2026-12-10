"""Pinned dictionary intake; seed metadata only, never a model input or SFT row."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import zipfile

ARCHIVE="aram_dictionary_v1.0.zip"
ARCHIVE_SHA256="87ca4c8b00164773ab67de47dcf577ce44f33acc2859548fdc36b871453b6ada"
ARCHIVE_BYTES=266107
FILES={
    "subject":("subject_dictionary.jsonl","subject_id",1950,"f03207cab1e59f352c7cb860519e8906e53b4ebe99215d76c7996241e8dd0d45"),
    "expression":("expression_dictionary.jsonl","expression_id",512,"558ca6f2bba6933cf2f71f4925af8b6ef6fa68e272a923ad0adc2d5210eff612"),
}

def need(test,message):
    if not test:raise ValueError(message)

def digest(data):return sha256(data).hexdigest()

@lru_cache(maxsize=1)
def _catalog(raw):
    need(len(raw)==ARCHIVE_BYTES and digest(raw)==ARCHIVE_SHA256,"dictionary archive identity mismatch")
    with zipfile.ZipFile(BytesIO(raw)) as z:
        names=z.namelist()
        need(len(names)==16 and len(set(names))==16 and all(re.fullmatch(r"[A-Za-z0-9_.-]+",n) for n in names),"dictionary archive members")
        need(sum(i.file_size for i in z.infolist())<=16*1024*1024 and z.testzip() is None,"dictionary ZIP integrity")
        hashes={}
        for line in z.read("SHA256SUMS.txt").decode("utf-8").splitlines():
            h,n=line.split("  ",1)
            need(re.fullmatch(r"[0-9a-f]{64}",h) and n not in hashes,"dictionary checksum entry")
            hashes[n]=h
        need(set(hashes)==set(names)-{"SHA256SUMS.txt"},"dictionary checksum coverage")
        for n,h in hashes.items():need(digest(z.read(n))==h,"dictionary internal hash mismatch")
        result={}
        for kind,(name,key,count,h) in FILES.items():
            data=z.read(name)
            need(digest(data)==h,"dictionary registered member hash mismatch")
            rows={}
            for line in data.decode("utf-8").splitlines():
                row=json.loads(line)
                k=row[key]
                need(isinstance(k,str) and k and k not in rows and row.get("review_status")=="generation_seed"
                     and row.get("training_allowed") is False,"dictionary seed metadata invalid")
                need(bool(row.get("provenance") if kind=="subject" else row.get("source")),"dictionary provenance missing")
                rows[k]=row
            need(len(rows)==count,"dictionary row count mismatch")
            result[kind]=rows
        return result

def catalog(path):
    p=Path(path)
    need(p.is_file() and not p.is_symlink() and p.stat().st_size==ARCHIVE_BYTES,"registered dictionary unavailable")
    # Cache by exact immutable bytes, not filename or mtime.
    return _catalog(p.read_bytes())

def verify_refs(root,refs):
    if not refs:return []
    root=Path(root).resolve()
    p=root/"references"/ARCHIVE
    need(p.resolve().is_relative_to(root),"dictionary path escape")
    entries=catalog(p)
    seen=set();out=[]
    for ref in refs:
        key=(ref["kind"],ref["entry_key"])
        need(ref["archive_sha256"]==ARCHIVE_SHA256 and key[0] in entries and key[1] in entries[key[0]]
             and key not in seen,"unknown or repeated dictionary seed reference")
        seen.add(key)
        # Return only stable references; never copy dictionary seed text into the replay or model messages.
        out.append(dict(ref))
    return out
