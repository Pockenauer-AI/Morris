"""F1 position collection and egwy7 labels. Does not open Malom."""
from common import OUT,ROOT,Watch,SPLIT,REV,family,partition,orient,save
from differential import Native
from tablebase.egwy7 import Reader
from collections import Counter
import argparse
import hashlib
import json
import random
import numpy as np

START=0x99000000000000
SEED=2017
SECTORS=(33,34,43,35,53,44,45,54,55,66,77,88,99,89,98,6633,5544,4445,4455,3356,3366,2266,2277,1178,1188)
# No object arrays, no native padding and no reachability claims for inverse positions.
ROW=np.dtype([("key","<u8"),("family","<u8"),("game","<i4"),("ply","<i4"),
              ("split","u1"),("wdl","i1"),("dtm","<i2")])


def simulate(rng,api,game):
    key=START
    quiet=0
    history=Counter()
    for ply in range(600):
        n=api.inspect(key)
        if n<0:
            raise RuntimeError("Bad generated state")
        history[key]+=1
        if n==0 or quiet>=50 or history[key]>=3:
            return
        if ply>=4:
            yield key,game,ply
        codes=api.codes[:n]
        # Three legal trajectory policies. The third also avoids immediate mills
        # when this can be done without passing up a capture.
        captures=[i for i,m in enumerate(codes) if m>>10!=31]
        i=rng.randrange(n)
        if game%3 and captures:
            i=rng.choice(captures)
        elif game%3==2:
            candidates=rng.sample(range(n),min(4,n))
            children=api.keys[:n]
            for j in candidates:
                k=api.inspect(children[j])
                if k<0:
                    raise RuntimeError("Bad child")
                if all(m>>10==31 for m in api.codes[:k]):
                    i=j
                    break
            api.inspect(key)
        quiet=0 if codes[i]&31==31 or codes[i]>>10!=31 else quiet+1
        if not quiet:
            history.clear()
        key=api.keys[i]
    raise RuntimeError("Unexpected trajectory cap")


def windows(rng,api,db,width,meta,watch):
    files=json.loads((ROOT/"docs/research/m2a/coverage.json").read_text())["files"]
    for s in SECTORS:
        name=("moving_" if s<100 else "placing_")+"_".join(str(s))+".mtb"
        size=files[name]["slots"]
        stats=dict(sector=s,physical=size,aliases=0,terminal=0,accepted=0,windows=[])
        meta.append(stats)
        for block in range(4):
            start=rng.randint(size*block//4,size*(block+1)//4-width)
            stats["windows"].append([start,width])
            for i in range(start,start+width):
                v=db.raw(s,i)
                if v["error"]!="ok":
                    raise RuntimeError(v["error"])
                if v["canonical_slot"]!=i:
                    stats["aliases"]+=1
                    continue
                key=int(v["key"],16)
                n=api.inspect(key)
                if n<0:
                    raise RuntimeError("Invalid inverse")
                if not n:
                    stats["terminal"]+=1
                    continue
                stats["accepted"]+=1
                yield key,-s,i
        watch.check()


def build(games,width,tag):
    w=Watch(360,256<<20,1100)
    rng=random.Random(SEED)
    native=Native()
    rows=[]
    seen=set()
    meta=[]
    def add(source):
        for key,game,ply in source:
            f=family(key)
            if f in seen:
                continue
            seen.add(f)
            rows.append((key,f,game,ply,partition(f),-2,-1))
    with Reader(mib=96) as db:
        for i in range(games):
            add(simulate(rng,native,i))
            if i%100==0:
                w.check()
        print("witnessed",len(rows),flush=True)
        add(windows(rng,native,db,width,meta,w))
        print("total",len(rows),flush=True)
        data=np.asarray(rows,dtype=ROW)
        del rows,seen
        assert np.unique(data["family"]).size==data.size
        # Do not expose final-test labels until the contenders have been frozen.
        ids=np.flatnonzero(data["split"]!=2)
        for j in range(0,len(ids),16384):
            b=ids[j:j+16384]
            results=db.batch(data["key"][b].tolist(),"block")
            for idx,v in zip(b,results,strict=True):
                if v.error or v.wdl not in (-1,0,1) or (v.dtm<0)!=(v.wdl==0) or v.dtm==0:
                    raise RuntimeError(f"Bad label for {idx}: {v.record()}")
                data["wdl"][idx],data["dtm"][idx]=v.wdl,v.dtm
            w.check()
        stats=db.stats()
    digest=hashlib.sha256(data.tobytes()).hexdigest()
    filename=OUT/(tag+".npy")
    np.save(filename,data,allow_pickle=False)
    counts={}
    for s,name in enumerate(("train","validation","sealed")):
        subset=data[data["split"]==s]
        counts[name]=dict(total=len(subset),games=int((subset["game"]>=0).sum()),
                          wdl=dict(Counter(map(str,subset["wdl"].tolist()))))
    info=dict(dtype=ROW.descr,content=digest,seed=SEED,version=1,split=SPLIT,revision=REV,
              counts=counts,games=games,inventory=meta,reader=stats,run=w.record(),size=filename.stat().st_size)
    save(OUT/(tag+".json"),info)
    print(counts,digest,info["run"],flush=True)


def load(tag="f1"):
    data=np.load(OUT/(tag+".npy"),allow_pickle=False)
    info=json.loads((OUT/(tag+".json")).read_text())
    if (info["split"]!=SPLIT or info["revision"]!=REV or data.dtype!=ROW or
        hashlib.sha256(data.tobytes()).hexdigest()!=info["content"]):
        raise ValueError("Wrong sample")
    return data


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--pilot",action="store_true")
    build(80,40,"pilot") if p.parse_args().pilot else build(4200,768,"f1")
