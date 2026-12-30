"""M2B serial Windows research binding, caller supplies M1 keys."""
import argparse
import ctypes as c
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from malom_acquire import DB, B, INFO, KEY

I, U, H = c.c_int, c.c_uint64, c.c_void_p
MODES = ("graph", "history", "variant")
ERRORS = "ok missing variant unsupported invalid history corrupt version io incomplete inconsistent".split()
NA = -2**31
POINTS = "a4 a7 d7 g7 g4 g1 d1 a1 b4 b6 d6 f6 f4 f2 d2 b2 c4 c5 d5 e5 e4 e3 d3 c3".split()


def checked(k):
    if not isinstance(k, int) or not 0 <= k < 2**64:
        raise ValueError("unsigned key required")
    return k


def check(status):
    if status:
        raise ValueError(ERRORS[status])


def notation(m):
    a, b, v = m & 31, m >> 5 & 31, m >> 10
    return ("" if a==31 else POINTS[a]+"-")+POINTS[b]+("" if v==31 else "x"+POINTS[v])


class Record(c.Structure):
    _fields_ = [(k, I) for k in "error sector S first raw slot resolved r d absolute wdl dtm rank".split()]

    def record(self):
        row = {k: getattr(self,k) for k,t in self._fields_}
        for k, v in row.items():
            if v == NA or (v == -1 and k in ("sector","first","raw","slot","resolved","dtm")):
                row[k] = None
        row["error"] = ERRORS[self.error]
        if self.error:
            row["wdl"] = None
        return row


class Choice(c.Structure):
    _fields_ = [("child",Record)] + [(k,I) for k in "move wdl dtm rank relative second strong ultra safe".split()]

    def record(self):
        return dict(child=self.child.record(), code=self.move, turn=notation(self.move),
                    wdl=None if self.child.error else self.wdl, dtm=None if self.dtm<0 else self.dtm,
                    rank=None if self.rank==NA else self.rank,
                    relative=None if self.relative==NA else self.relative,
                    second=None if self.second==NA else self.second,
                    wdl_optimal=None if self.safe<0 else bool(self.safe),
                    distance_optimal=None if self.strong<0 else self.strong==0,
                    preferred=None if self.ultra<0 else self.ultra==0,
                    strong_group=None if self.strong<0 else self.strong,
                    ultra_group=None if self.ultra<0 else self.ultra)


class Reader:
    descriptor = dict(teacher="Malom/Standard-DD-89adjusted", revision=INFO, key_sha256=KEY,
                      rules="std-graph-v1", units="completed plies", perspective="mover")

    def __init__(self, path=DB, mib=8):
        if not 1<=mib<=128:
            raise ValueError("cache 1..128 MiB")
        self.lib = c.CDLL(str(B/"malom.dll"))
        self.handle = H()

        def bind(name, result, *args):
            f = getattr(self.lib, "mal_"+name)
            f.argtypes, f.restype = args,result
            return f

        R, P = c.POINTER(Record), c.POINTER(U)
        self.release = bind("close",None,H)
        self.single = bind("query",None,H,U,I,R)
        self.bulk = bind("batch",I,H,P,I,I,R)
        self.order = bind("rank",I,H,U,I,R,c.POINTER(Choice),c.POINTER(I))
        self.counters = bind("stats",None,H,P)
        self.inv = bind("inverse",I,H,I,I,P)
        self.locate = bind("index",I,H,U)
        check(bind("open",I,c.c_wchar_p,I,c.POINTER(H))(str(Path(path).resolve()),mib,self.handle))

    def __enter__(self):
        if not self.handle:
            raise RuntimeError("closed")
        return self

    def close(self):
        if getattr(self,"handle",None):
            self.release(self.handle)
            self.handle = None

    def __exit__(self, *exc):
        self.close()

    __del__ = close

    @property
    def ptr(self):
        return self.__enter__().handle

    def query(self,k,mode="graph"):
        row = Record()
        self.single(self.ptr,checked(k),MODES.index(mode),row)
        return row

    def batch(self,keys,order="block"):
        n = len(keys)
        if n>1048576:
            raise ValueError("split batch")
        rows = (Record*n)()
        check(self.bulk(self.ptr,(U*n)(*map(checked,keys)),n,("input","sector","block").index(order),rows))
        return rows

    def index(self,k):
        slot = self.locate(self.ptr,checked(k))
        if slot<0:
            raise ValueError("invalid")
        return slot

    def inverse(self,sector,slot):
        if not 0<=sector<10000 or not 0<=slot<2**31:
            raise ValueError("invalid")
        k = U()
        check(self.inv(self.ptr,sector,slot,k))
        return k.value

    def rank(self,k,mode="graph"):
        root, n, rows = Record(), I(), (Choice*324)()
        status = self.order(self.ptr,checked(k),MODES.index(mode),root,rows,n)
        return ERRORS[status],root,rows[:n.value]

    def evaluate(self,k,mode="graph"):
        status,root,actions = self.rank(k,mode)
        return dict(status=status,root=root.record(),actions=[a.record() for a in actions])

    def stats(self):
        data = (U*6)()
        self.counters(self.ptr,data)
        return dict(zip("opens reads bytes hits handles pages".split(),data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("task",choices=["query","moves"])
    parser.add_argument("key",type=lambda s:int(s,0),nargs="?",default=0x99000000000000)
    args = parser.parse_args()
    with Reader() as db:
        print(json.dumps(db.evaluate(args.key) if args.task=="moves" else db.query(args.key).record(),indent=2))
