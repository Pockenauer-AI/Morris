"""Batched graph action labels. Successor values are internal to the root audit."""
from common import OUT,ROOT,Watch,family,partition,orient,state_text,save,SPLIT,REV
from sample import load
from differential import Native
from tablebase.egwy7 import Reader
from collections import Counter
import argparse
import json
import random
import hashlib


def action_rows(keys,db,api,train=(),size=256):
    """Deduplicate by canonical family, retain the exact literal move order."""
    for start in range(0,len(keys),size):
        group=keys[start:start+size]
        records={}
        roots=[]
        for key in group:
            n=api.inspect(key)
            if n<=0:
                raise ValueError(state_text(key))
            moves=api.codes[:n]
            children=api.keys[:n]
            child_families=[family(k) for k in children]
            for f,k in zip(child_families,children):
                records.setdefault(f,k)
            roots.append((key,moves,child_families))
        values=db.batch(list(records.values()),"block")
        parents=db.batch(group,"block")
        if any(v.error for v in values) or any(v.error for v in parents):
            raise ValueError("Missing or corrupt child")
        lookup={f:(-v.wdl,v.dtm+1 if v.dtm>=0 else -1) for f,v in zip(records,values,strict=True)}
        for (key,moves,children),root in zip(roots,parents,strict=True):
            labels=[lookup[f] for f in children]
            w,d=max(labels,key=lambda x:(x[0],-x[0]*x[1]))
            if (w,d)!=(root.wdl,root.dtm) or len(set(moves))!=len(moves):
                raise ValueError(("backup",state_text(key)))
            yield dict(pos=state_text(key),w=w,d=d,m=moves,y=[x[0] for x in labels],
                       t=[x[1] for x in labels],overlap=sum(f in train for f in children))


def choose(data,split,counts,seed):
    rng=random.Random(seed)
    answer=[]
    for real,n in zip((True,False),counts,strict=True):
        ids=[int(i) for i in ((data["split"]==split)&((data["game"]>=0)==real)).nonzero()[0]]
        rng.shuffle(ids)
        if len(ids)<n:
            raise ValueError("Not enough unique roots")
        answer.extend(ids[:n])
    return answer


def generate(mode):
    if mode=="final" and not (ROOT/"configs"/"contenders.json").is_file():
        raise ValueError("Freeze contenders first")
    watch=Watch(300,128<<20,1000)
    data=load("pilot" if mode=="pilot" else "f1")
    split,counts,seed={"pilot":(1,(60,30),2000),"dev":(1,(1200,600),2001),
                       "final":(2,(2400,1200),2002),"policy":(0,(14000,6000),2003)}[mode]
    ids=choose(data,split,counts,seed)
    train=set(data["family"][data["split"]==0].tolist())
    if mode=="final":
        for source in ("active","practice"):
            extra=load(source)
            assert (extra["split"]==0).all()
            train.update(extra["family"].tolist())
    keys=[int(data["key"][i]) for i in ids]
    if split and any(family(k) in train for k in keys):
        raise RuntimeError("Leakage")
    rows=[]
    with Reader(mib=96) as db:
        for i,row in enumerate(action_rows(keys,db,Native(),train)):
            index=ids[i]
            if split!=2 and (row["w"],row["d"])!=(int(data["wdl"][index]),int(data["dtm"][index])):
                raise ValueError("Mismatched value records")
            row["source"]=int(data["game"][index])
            row["ply"]=int(data["ply"][index])
            if i%64==0:
                e=db.evaluate(keys[i])
                assert e["status"]=="ok"
                assert [(a["code"],a["wdl"],a["dtm"] if a["dtm"] is not None else -1)
                        for a in e["actions"]]==list(zip(row["m"],row["y"],row["t"]))
                watch.check()
            rows.append(row)
    path=OUT/(mode+"-roots.json")
    save(path,rows)
    summary=dict(mode=mode,split=SPLIT,seed=seed,revision=REV,count=len(rows),
        hash=hashlib.sha256(path.read_bytes()).hexdigest(),wdl=dict(Counter(str(row["w"]) for row in rows)),
        unique=sum(row["y"].count(row["w"])==1 for row in rows),
        separated=sum(row["overlap"]==0 for row in rows),high_dtm=sum(row["d"]>=50 for row in rows),
        captures=sum(any(m>>10!=31 for m in row["m"]) for row in rows),
        actions=sum(len(row["m"]) for row in rows),overlapPool=len(train),run=watch.record())
    save(OUT/(mode+"-labels.json"),summary)
    print(summary,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("pilot","dev","policy","final"))
    generate(p.parse_args().mode)
