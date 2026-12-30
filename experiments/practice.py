"""Fresh, stronger trajectories and near neighbors. All supervision remains egwy7 only."""
from common import OUT,Watch,SPLIT,REV,save,family,partition,orient
from differential import Native,U16,U64,INT,UINT
from tablebase.egwy7 import Reader
from labels import action_rows
from sample import START,ROW,load
from runbench import bounded
import argparse
import random
import hashlib
import json
import numpy as np
from collections import Counter


def collect(small):
    watch=Watch(660,320<<20,1150)
    tag="practice-small" if small else "practice"
    count=64 if small else 4096
    seed=3833
    rng=random.Random(seed)
    bounded(["node","experiments/practice.mjs",str(OUT),tag,str(count)],420,950)
    lines=OUT/(tag+"-lines.json")
    games=json.loads(lines.read_text())
    assert len(games)==count
    api=Native()
    used=set()
    train=set()
    for source in ("f1","active"):
        data=load(source)
        used.update(data["family"].tolist())
        train.update(data["family"][data["split"]==0].tolist())
    # Reserve the exact development openings too. Final openings are in split 2.
    used.update(int(o["family"]) for o in json.loads((OUT/"dev-openings.json").read_text()))
    active=[];dev=[]
    for i,moves in enumerate(games):
        n=len(moves)
        keys,results=(U64*(n+1))(),(INT*(n+1))()
        clocks,visits=(UINT*(n+1))(),(UINT*(n+1))()
        rc=api.replay(START,50,3,(U16*n)(*moves),n,keys,results,clocks,visits)
        if rc or any(results[:n]) or (not results[n] and n!=180):
            raise ValueError("Inconsistent history")
        validation=i%5==0
        def add(key,ply):
            f=family(key)
            if f in used or partition(f)!=int(validation):
                return
            used.add(f)
            (dev if validation else active).append((key,f,i,ply,int(validation),-2,-1))
        for ply in range(5,n):
            key=keys[ply]
            a,b,h,k=orient(key)
            if a.bit_count()==b.bit_count()==3 and h+k==0:
                break
            add(key,ply)
            # Sample only witnessed positions in validation. Stop branches before
            # any possible repetition/clock ambiguity when making alternatives.
            if not validation and ply<32 and clocks[ply]<7:
                size=api.inspect(key)
                choices=[j for j in range(size) if api.codes[j]!=moves[ply]]
                for j in rng.sample(choices,min(2,len(choices))):
                    child=api.keys[j]
                    if api.inspect(child)>0:
                        add(child,ply+1)
                    api.inspect(key)
        if i%100==0:watch.check()
    rng.shuffle(dev)
    size=20 if small else 1800
    assert len(dev)>=size
    dev=dev[:size]
    data=np.array(active,dtype=ROW)
    train.update(data["family"].tolist())
    del active,used
    with Reader(mib=96) as db:
        for i in range(0,len(data),16384):
            b=data[i:i+16384]
            for r,v in zip(b,db.batch(b["key"].tolist(),"block"),strict=True):
                if v.error or v.wdl not in (-1,0,1) or (v.dtm<0)!=(v.wdl==0) or v.dtm==0:
                    raise ValueError("Missing or corrupt value")
                r["wdl"],r["dtm"]=v.wdl,v.dtm
            watch.check()
        assert all(partition(f)==1 and f not in train for k,f,*_ in dev)
        result=[dict(r,source=item[2],ply=item[3]) for item,r in
                zip(dev,action_rows([k for k,*_ in dev],db,api,train),strict=True)]
    np.save(OUT/(tag+".npy"),data,allow_pickle=False)
    save(OUT/(tag+"-roots.json"),result)
    receipt=dict(seed=seed,split=SPLIT,revision=REV,content=hashlib.sha256(data.tobytes()).hexdigest(),
        play=json.loads((OUT/(tag+"-play.json")).read_text()),lines=hashlib.sha256(lines.read_bytes()).hexdigest(),
        training=len(data),unique=int(len(np.unique(data["family"]))),
        new_wdl=Counter(map(str,data["wdl"].tolist())),validation=len(result),
        validation_hash=hashlib.sha256((OUT/(tag+"-roots.json")).read_bytes()).hexdigest(),
        dev_wdl=Counter(str(r["w"]) for r in result),run=watch.record())
    assert receipt["unique"]==receipt["training"]
    save(OUT/(tag+".json"),receipt)
    print(receipt)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--small",action="store_true")
    collect(p.parse_args().small)
