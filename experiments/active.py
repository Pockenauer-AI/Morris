"""Generate independent development relatives of training errors without probing final roots."""
from common import OUT,Watch,SPLIT,REV,family,partition,save
from sample import load,ROW
from labels import action_rows
from differential import Native
from reference import State
from tablebase.egwy7 import Reader
from collections import Counter
import json
import random
import hashlib
import numpy as np


def mine():
    watch=Watch(360,256<<20,950)
    seed=3221
    rng=random.Random(seed)
    rows=json.loads((OUT/"policy-roots.json").read_text())
    picks=json.loads((OUT/"policy-mine-v24-moves.json").read_text())
    data=load()
    used=set(data["family"].tolist())
    train=set(data["family"][data["split"]==0].tolist())
    api=Native()
    failures=[]
    counts=Counter()
    for row,pick in zip(rows,picks,strict=True):
        if row["y"][row["m"].index(pick)]>=row["w"]:
            continue
        key=State.parse(row["pos"]).key()
        assert family(key) in train and partition(family(key))==0
        counts["failures"]+=1
        counts["placing"]+=int(bool(key>>48&15))
        counts["unique"]+=row["y"].count(row["w"])==1
        counts["take"]+=any(m>>10!=31 for m in row["m"])
        counts["two_steps"]+=row["w"]==1 and row["y"][row["m"].index(pick)]<0
        failures.append((key,row,pick))
    rng.shuffle(failures)
    # Keep separate source families for training and development expansion.
    proposed=[[],[]]
    for i,(key,row,pick) in enumerate(failures):
        split=int(i%4==0)
        n=api.inspect(key)
        assert row["m"]==api.codes[:n]
        children=api.keys[:n]
        best=[k for k,y in zip(children,row["y"]) if y==row["w"]]
        for j in range(108):
            # One third worse moves, one third safe alternatives, one third all turns.
            k=children[row["m"].index(pick)] if j%3==0 else rng.choice(best if j%3==1 else children)
            for depth in range(1,rng.randint(3,6)+1):
                m=api.inspect(k)
                if m<0:
                    raise RuntimeError("Bad continuation")
                if not m:
                    break
                f=family(k)
                if f not in used and partition(f)==split:
                    used.add(f)
                    # Only assert a forward witness when original placement and
                    # continuation rule out historical adjudication before this root.
                    game=row["source"] if row["source"]>=0 and key>>48&15 else -100
                    proposed[split].append((k,f,game,row["ply"]+depth,split,-2,-1))
                takes=[a for a,turn in enumerate(api.codes[:m]) if turn>>10!=31]
                k=api.keys[rng.choice(takes) if takes and j%2 else rng.randrange(m)]
        if i%32==0:
            watch.check()
    rng.shuffle(proposed[1])
    dev=proposed[1][:1200]
    assert len(dev)==1200 and len(proposed[0])>20000
    active=np.array(proposed[0],dtype=ROW)
    train.update(active["family"].tolist())
    with Reader(mib=96) as db:
        for i in range(0,len(active),16384):
            b=active[i:i+16384]
            for r,v in zip(b,db.batch(b["key"].tolist(),"block"),strict=True):
                if v.error or v.wdl not in (-1,0,1) or (v.dtm<0)!=(v.wdl==0) or v.dtm==0:
                    raise ValueError("Missing or corrupt value")
                r["wdl"],r["dtm"]=v.wdl,v.dtm
            watch.check()
        assert all(partition(f)==1 and f not in train for k,f,*_ in dev)
        result=[dict(r,source=item[2],ply=item[3]) for item,r in
                zip(dev,action_rows([k for k,*_ in dev],db,api,train),strict=True)]
    np.save(OUT/"active.npy",active,allow_pickle=False)
    save(OUT/"related-roots.json",result)
    receipt=dict(seed=seed,split=SPLIT,revision=REV,content=hashlib.sha256(active.tobytes()).hexdigest(),
        source=counts,additional=len(active),unique=int(len(np.unique(active["family"]))),
        new_wdl=Counter(map(str,active["wdl"].tolist())),related=len(result),
        related_hash=hashlib.sha256((OUT/"related-roots.json").read_bytes()).hexdigest(),
        run=watch.record())
    assert receipt["unique"]==receipt["additional"]
    save(OUT/"active.json",receipt)
    print(receipt)


if __name__=="__main__":
    mine()
