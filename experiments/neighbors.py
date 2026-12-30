"""Post-selection sensitivity check. No learned changes, new labels or further tuning."""
from common import OUT,ROOT,Watch,SPLIT,save,family,partition,transform,orient
from differential import Native
from reference import State
from pairs import digest
from compare import read
from sample import load
from collections import Counter
import json
import numpy as np


def audit():
    watch=Watch(360,4<<20,1150)
    roots=read("final-roots")
    assert len(roots)==3600 and digest(OUT/"final-roots.json")==read("final-labels")["hash"]
    target={}
    test=set()
    for i,r in enumerate(roots):
        key=State.parse(r["pos"]).key()
        f=family(key)
        assert partition(f)==2 and f not in test
        test.add(f)
        a,b,h,k=orient(key)
        for t in range(16):
            u,v=transform(a,t),transform(b,t)
            for match in [u+(v<<24)+(h<<48)+(k<<52),v+(u<<24)+(k<<48)+(h<<52)+(1<<56)]:
                assert target.setdefault(match,i)==i

    train={}
    dev={}
    for tag in ["pilot","f1","active","practice"]:
        data=load(tag)
        for split,collection in [(0,train),(1,dev)]:
            part=data[data["split"]==split]
            collection.update(zip(part["family"].tolist(),part["key"].tolist()))
    policy=set()
    for tag in ["pilot","dev","policy","related","flying","practice-small","practice"]:
        for r in read(tag+"-roots"):
            key=State.parse(r["pos"]).key()
            f=family(key)
            if tag=="policy":
                assert f in train and partition(f)==0
                policy.add(f)
            else:
                assert partition(f)==1
                dev[f]=key
    assert len(policy)==20000 and not test.intersection(train) and not test.intersection(dev)
    assert not set(train).intersection(dev)
    print("Distinct prior roots",len(train),len(dev),len(test),flush=True)

    api=Native()
    # Full reverse audit without a second teacher call. Match both literal
    # colors and every spatial image of each target in generated child keys.
    incoming=[set(),set()]
    labeled=set()
    stats=Counter()
    for j,values in enumerate((train,dev)):
        for i,(f,k) in enumerate(values.items()):
            n=api.inspect(k)
            assert n>0
            stats["trainEdges" if j==0 else "devEdges"]+=n
            for child in api.keys[:n]:
                hit=target.get(child)
                if hit is not None:
                    incoming[j].add(hit)
                    if f in policy:
                        labeled.add(hit)
            if i%16384==0:
                watch.check()
    outgoing=[set(),set()]
    for i,r in enumerate(roots):
        k=State.parse(r["pos"]).key()
        size=api.inspect(k)
        assert api.codes[:size]==r["m"]
        children=[family(c) for c in api.keys[:size]]
        for j,values in enumerate((train,dev)):
            if any(f in values for f in children):
                outgoing[j].add(i)
        if i%512==0:
            watch.check()
    all_ids=set(range(len(roots)))
    subsets={"all":all_ids,"noPolicySuccessor":all_ids-labeled,
             "distantFromTraining":all_ids-incoming[0]-outgoing[0],
             "distantFromEither":all_ids-incoming[0]-outgoing[0]-incoming[1]-outgoing[1]}
    results={}
    for name in json.loads((ROOT/"configs/contenders.json").read_text())["candidates"]:
        path=OUT/f"blind-{name}-answers.jsonl"
        spec=read(f"blind-{name}-scores")
        assert digest(path)==spec["sha256"]
        picks=[]
        for line in path.read_text().splitlines():
            block=json.loads(line)
            assert block["offset"]==len(picks) and block["token"]==spec["spec"]["token"]
            picks.extend(row[0] for row in block["rows"])
        assert len(picks)==len(roots)
        scores={}
        for tag,ids in subsets.items():
            c=Counter(n=len(ids))
            for i in sorted(ids):
                row=roots[i]
                w=row["w"]
                after=row["y"][row["m"].index(picks[i])]
                assert after<=w
                c["witnessed"]+=row["source"]>=0
                c["harm"]+=after<w
                c["winDraw"]+=w==1 and after==0
                c["winLoss"]+=w==1 and after==-1
                c["drawLoss"]+=w==0 and after==-1
                c["unique"]+=row["y"].count(w)==1
                c["uniqueCorrect"]+=row["y"].count(w)==1 and after==w
            scores[tag]=dict(c)
        assert scores["all"]["harm"]==read("accuracy")["groups"][name]["metrics"]["harm"]
        results[name]=scores
    meta=dict(split=SPLIT,train=len(train),dev=len(dev),test=len(test),directOverlap=0,
              trainParentsOfTest=len(incoming[0]),devParentsOfTest=len(incoming[1]),
              trainChildrenOfTest=len(outgoing[0]),devChildrenOfTest=len(outgoing[1]),
              testRootsAmongPolicyChildren=len(labeled),**stats)
    print(meta)
    for name,s in results.items():
        print(name,[(k,v['harm'],v['n']) for k,v in s.items()])
    save(OUT/"neighbors.json",dict(metadata=meta,scores=results,run=watch.record(),
                                  source=digest(ROOT/"experiments/neighbors.py")))


if __name__=="__main__":
    audit()
