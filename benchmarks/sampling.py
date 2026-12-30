"""Small feasibility pilot. No corpus output. Record only counts and sampling costs."""
from collections import Counter
import json
from pathlib import Path
import random
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tablebase"),str(ROOT/"tests")]
from egwy7 import Reader, REV
from reference import Game, State, WIRE_INDEX

SEED=72719
rng=random.Random(SEED)
N=4096


def boards():
    # Uniform over ordered disjoint triples, independently of symmetry weights.
    for _ in range(N):
        b=list("wwwbbb"+"."*18)
        rng.shuffle(b)
        yield State("".join(b),0,0,"w").key()


def slots(db,mode):
    if mode=="sequential":
        for i in range(210140):
            item=db.raw(33,i)
            if item["error"]!="ok":
                raise ValueError(item)
            if i==item["canonical_slot"]:
                yield int(item["key"],16)
    else:
        produced=0
        while produced<N:
            i=rng.randrange(210140)
            item=db.raw(33,i)
            if item["error"]!="ok":
                raise ValueError(item)
            if mode=="unique" and i!=item["canonical_slot"]:
                continue
            produced+=1
            yield int(item["key"],16)


def games(bias):
    for _ in range(128):
        g=Game(limits=(50,3))
        for _ in range(1024):
            turns=g.state.turns()
            if g.status(turns):
                break
            yield g.state.key()
            if bias:
                turns=([t for t in turns if t.victim is not None] or turns)
            g=g.next(rng.choice(turns))
        else:
            raise RuntimeError("replay bound")


def summarize(db,stream,policy):
    start=time.perf_counter()
    labels=Counter()
    strata=Counter()
    unique=set()
    roots=high=single=actions=0
    # Cap each class at 16 unique families, keeping no labels outside this function.
    balanced={v:[] for v in (-1,0,1)}
    def consume(keys):
        nonlocal roots,high,single,actions
        for key,row in zip(keys,db.batch(keys),strict=True):
            if row.error:
                raise RuntimeError(row.record())
            roots+=1
            labels[row.wdl]+=1
            strata[row.sector]+=1
            family=(row.sector,row.slot)
            high+=row.dtm>=20
            if family in unique:
                continue
            unique.add(family)
            if len(balanced[row.wdl])<16:
                balanced[row.wdl].append(key)
            if actions<256:
                result=db.evaluate(key)
                if result["status"]!="ok":
                    raise RuntimeError(result["status"])
                single+=sum(a["wdl_optimal"] for a in result["actions"])==1
                actions+=1
    buf=[]
    for key in stream:
        buf.append(key)
        if len(buf)==1024:
            consume(buf)
            buf=[]
    if buf:
        consume(buf)
    print(json.dumps(dict(revision=REV,seed=SEED,policy=policy,positions=roots,
                          unique=len(unique),sectors=len(strata),wdl=[labels[v] for v in (1,0,-1)],
                          long_20=high,action_roots=actions,unique_best=single,
                          balanced_per_class=min(map(len,balanced.values())),
                          elapsed=time.perf_counter()-start)),flush=True)


if __name__=="__main__":
    with Reader() as db:
        summarize(db,boards(),"raw33")
        for mode in ("physical","unique","sequential"):
            summarize(db,slots(db,mode),mode)
        if "--sector-only" not in sys.argv:
            for bias in (False,True):
                summarize(db,games(bias),"capture_first" if bias else "uniform_turns")
