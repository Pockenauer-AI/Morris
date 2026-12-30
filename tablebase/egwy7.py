"""M2A Windows binding. A Reader owns one serial cache. Keys are M1 uint64s."""
from __future__ import annotations
import argparse
import ctypes as c
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT / "scripts"))
from egwy import DB, REV, BIN

DLL = ROOT / "build/teacher/mtb.dll"
U64, I, Handle = c.c_uint64, c.c_int, c.c_void_p
ERRORS = "ok missing variant unsupported invalid history corrupt version io incomplete inconsistent".split()
ORDER = ("input", "sector", "block")
POINTS = "a4 a7 d7 g7 g4 g1 d1 a1 b4 b6 d6 f6 f4 f2 d2 b2 c4 c5 d5 e5 e4 e3 d3 c3".split()


class Result(c.Structure):
    _fields_ = [("slot",U64),("sector",I),("dtm",I),("raw",I),("rank",I),
                ("wdl",c.c_int8),("error",c.c_int8)]

    def record(self):
        return dict(error=ERRORS[self.error], sector=self.sector if self.sector>=0 else None,
                    slot=None if self.slot==2**64-1 else self.slot,
                    wdl=None if self.error else self.wdl, dtm=None if self.dtm<0 else self.dtm,
                    raw=None if self.raw<0 else self.raw, strategic_rank=None)


class Action(c.Structure):
    _fields_ = [("child",Result),("code",I),("wdl",I),("dtm",I),("best",I),("progress",I)]

    def record(self, root, complete):
        a,b,v = self.code & 31, self.code >> 5 & 31, self.code >> 10
        text = ("" if a==31 else POINTS[a]+"-")+POINTS[b]+("" if v==31 else "x"+POINTS[v])
        harm = {(1,0): "win_to_draw", (1,-1): "win_to_loss", (0,-1): "draw_to_loss"}
        return dict(turn=text,code=self.code,child=self.child.record(),
                    wdl=None if self.child.error else self.wdl, dtm=None if self.dtm<0 else self.dtm,
                    wdl_optimal=bool(self.best) if complete else None,
                    distance_optimal=bool(self.progress) if complete else None,
                    degradation=harm.get((root.wdl,self.wdl)) if complete else None)


def valid_word(value):
    if not isinstance(value,int) or not 0<=value<2**64:
        raise ValueError("expected unsigned 64-bit integer")
    return value


class Reader:
    def __init__(self, path=DB, mib=32):
        if not 1<=mib<=256:
            raise ValueError("cache must be 1..256 MiB")
        self.lib = c.CDLL(str(DLL))
        self.handle = None
        def bind(name, result, *args):
            f = getattr(self.lib, "mtb_"+name+"_v1")
            f.restype, f.argtypes = result, args
            return f
        if bind("revision",c.c_char_p)().decode()!=REV:
            raise RuntimeError("wrong teacher build")
        self.close_fn = bind("close",None,Handle)
        out = c.POINTER(Result)
        pu = c.POINTER(U64)
        self.call = bind("query",I,Handle,U64,I,out)
        self.call_batch = bind("batch",I,Handle,pu,out,c.c_size_t,I)
        self.call_raw = bind("raw",I,Handle,I,U64,out,pu,pu)
        self.call_stats = bind("stats",I,Handle,pu,I)
        self.call_moves = bind("turns",I,Handle,U64,out,c.POINTER(Action),I,c.POINTER(I))
        self.handle = bind("open",Handle,c.c_char_p,c.c_uint)(str(path).encode(),mib)
        if not self.handle:
            raise RuntimeError("cannot allocate table reader")

    def __enter__(self):
        return self

    def close(self):
        if self.handle:
            self.close_fn(self.handle)
            self.handle = None

    def __exit__(self, *exc):
        self.close()

    def __del__(self):
        if getattr(self,"handle",None):
            self.close()

    def query(self, key, mode="graph"):
        r = Result()
        if self.call(self.handle,valid_word(key),("graph","history","variant").index(mode),c.byref(r)):
            raise RuntimeError("query failed")
        return r

    def batch(self, keys, order="block"):
        n = len(keys)
        if n>1048576:
            raise ValueError("split into batches of at most 1048576")
        source = (U64*n)(*(valid_word(k) for k in keys))
        rows = (Result*n)()
        if self.call_batch(self.handle,source,rows,n,ORDER.index(order)):
            raise RuntimeError("batch failed")
        return rows

    def raw(self, sector, slot):
        if not 0<=sector<=9999:
            raise ValueError("invalid sector ID")
        r, key, canonical = Result(), U64(), U64()
        if self.call_raw(self.handle,sector,valid_word(slot),c.byref(r),c.byref(key),c.byref(canonical)):
            raise RuntimeError("slot lookup failed")
        return dict(**r.record(),key=None if r.error else f"0x{key.value:016x}",
                    canonical_slot=None if r.error else canonical.value)

    def evaluate(self, key):
        actions, root, err = (Action*324)(), Result(), I()
        n = self.call_moves(self.handle,valid_word(key),c.byref(root),actions,324,c.byref(err))
        if n<0:
            raise RuntimeError("evaluation failed")
        return dict(root=root.record(),status=ERRORS[err.value],
                    actions=[a.record(root,not err.value) for a in actions[:n]])

    def stats(self, reset=False):
        data = (U64*6)()
        if self.call_stats(self.handle,data,reset):
            raise RuntimeError("stats failed")
        return dict(zip(("hits","misses","opens","decoded_bytes","pages","handles"),data))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command",choices=["query","moves","raw"])
    parser.add_argument("--pos",default="start")
    parser.add_argument("--play",nargs="+",default=[])
    parser.add_argument("--sector",type=int,default=33)
    parser.add_argument("--slot",type=int,default=0)
    parser.add_argument("--mib",type=int,default=32)
    args = parser.parse_args()
    with Reader(mib=args.mib) as reader:
        if args.command=="raw":
            obj=reader.raw(args.sector,args.slot)
        else:
            command=[BIN / "morris.exe","inspect","--pos",args.pos]
            if args.play:
                command.extend(["--play",*args.play])
            info=json.loads(subprocess.check_output(command))
            key=int(info["key"],16)
            obj=reader.query(key).record() if args.command=="query" else reader.evaluate(key)
            obj.update(position=info["position"],key=info["key"])
        print(json.dumps(dict(teacher="egwy7",revision=REV,rules="std-graph-v1",**obj)))
        if obj.get("error",obj.get("status"))!="ok":
            raise SystemExit(2)


if __name__=="__main__":
    main()
