"""Shared experiment invariants. F1 uses mover-relative canonical 16-map families."""
from __future__ import annotations
from pathlib import Path
import datetime
import hashlib
import json
import os
import shutil
import struct
import sys
import time
import psutil

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/"tests"),str(ROOT/"scripts")]
from egwy import DATA, REV, external

OUT=DATA/"experiment_artifacts"/"campaign"
external(OUT)
SPLIT="morris-f1-1009"
MASK=(1<<24)-1


def resource_check(extra=0,ram=600):
    if shutil.disk_usage(DATA).free<(50<<30)+extra:
        raise OSError("50 GiB floor at risk")
    if psutil.virtual_memory().available < ram<<20:
        raise MemoryError("Insufficient immediately available RAM")
    external(OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    return {"free":shutil.disk_usage(DATA).free,"available":psutil.virtual_memory().available}


class Watch:
    def __init__(self,seconds=300,extra=0,ram=600):
        self.started=time.monotonic()
        self.start=datetime.datetime.now(datetime.timezone.utc).isoformat()
        self.cpu=time.process_time()
        self.seconds=seconds
        self.min=resource_check(extra,ram)
        self.proc=psutil.Process()

    def check(self):
        if time.monotonic()-self.started>self.seconds:
            raise TimeoutError("Experiment budget")
        for k,v in resource_check(ram=400).items():
            self.min[k]=min(v,self.min[k])

    def record(self):
        mem=self.proc.memory_info()
        return dict(start=self.start,elapsed=round(time.monotonic()-self.started,3),
                    cpu=round(time.process_time()-self.cpu,3),peak_bytes=getattr(mem,"peak_wset",mem.rss),
                    minimum_sampled=self.min,limit=self.seconds)


def save(path,data):
    if path.is_relative_to(OUT):
        external(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    part=path.with_suffix(path.suffix+".tmp")
    part.write_text(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n","utf8",newline="\n")
    os.replace(part,path)


def transform_byte(x,s):
    return sum(1<<(((i if s<4 else -i)+2*(s&3))&7) for i in range(8) if x>>i&1)


MAP=[[transform_byte(i,s) for i in range(256)] for s in range(8)]


def transform(x,s):
    m=MAP[s&7]
    a,b,c=m[x&255],m[x>>8&255],m[x>>16&255]
    return a<<16|b<<8|c if s&8 else a|b<<8|c<<16


def orient(key):
    a,b,h,k=key&MASK,key>>24&MASK,key>>48&15,key>>52&15
    return (b,a,k,h) if key>>56 else (a,b,h,k)


def family(key):
    a,b,h,k=orient(key)
    x,y=min((transform(a,s),transform(b,s)) for s in range(16))
    return x | y<<24 | h<<48 | k<<52


def partition(f):
    code=hashlib.sha256(SPLIT.encode("ascii")+struct.pack("<Q",f)).digest()
    n=int.from_bytes(code[:8],"big")%10000
    return 0 if n<8000 else 1 if n<9000 else 2


def state_text(key):
    return f"{key&MASK:06x}/{key>>24&MASK:06x}/{key>>48&15}{key>>52&15}/{'b' if key>>56 else 'w'}"
