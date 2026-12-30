"""Two-decision proxy panel. Keep all roots, replies, and labels on the research machine."""
from common import OUT,Watch,SPLIT,REV,save,state_text,family,partition
from agents.pressure import Rank
from reference import State
from differential import Native
from tablebase.egwy7 import Reader
from runbench import bounded
from judge import bootstrap
from collections import defaultdict
import hashlib
import json
import random
import sys


def replies(request,keys):
    keys=list(dict.fromkeys(state_text(k) for k in keys))
    save(OUT/(request+"-input.json"),keys)
    bounded(["node","experiments/proxies.mjs",str(OUT),request],120)
    out=json.loads((OUT/(request+"-output.json")).read_text())
    assert set(out)==set(keys)
    return out


def run(stage):
    if stage not in ("pilot","dev"):
        raise ValueError(stage)
    watch=Watch(420,128<<20,1000)
    seed=3413
    rng=random.Random(seed)
    db=Reader(mib=96)
    rank=Rank(db,Native(),watch,650000)
    rows=json.loads((OUT/"dev-roots.json").read_text())
    n=3 if stage=="pilot" else 64
    roots=[]
    for place in (True,False):
        part=[r for r in rows if r["w"]==0 and 1<r["y"].count(0)<=10 and r["source"]>=0 and
              (r["pos"].split("/")[2]!="00")==place]
        rng.shuffle(part)
        roots.extend(part[:n])
    assert len(roots)==2*n
    keys=[State.parse(row["pos"]).key() for row in roots]
    assert all(partition(family(k))==1 for k in keys)
    rank.fill(keys)
    chosen={}
    for i,k in enumerate(keys):
        safe=rank.ties(k)
        assert [a.action for a in safe]==[m for m,w in zip(roots[i]["m"],roots[i]["y"]) if w==0]
        chosen[i,"neutral"]=rng.choice(safe)
        for method in ("fraction","weighted","second"):
            chosen[i,method]=rank.order(k,method)[0]
            assert chosen[i,method] in safe
        if i%16==0:
            print("root",i,"queries",rank.seen,flush=True)
    tag="pressure-"+stage
    first=replies(tag+"-1",(a.key for a in chosen.values()))
    scores={}
    second={}
    for (i,method),choice in chosen.items():
        edges={a.action:a for a in rank.cache[choice.key]}
        for opponent,m in first[state_text(choice.key)].items():
            arc=edges[m]
            ident=i,method,opponent
            if arc.outcome<0:
                scores[ident]=(1,1)
            else:
                assert arc.outcome==0
                second[ident]=arc.key
    rank.fill(second.values())
    rank.fill(c.key for k in second.values() for c in rank.ties(k))
    target={}
    for ident,key in second.items():
        # All policies use the same second-action rule, isolating the first choice.
        target[ident]=rank.most(rank.ties(key)).key
    last=replies(tag+"-2",target.values())
    for ident,key in target.items():
        action=last[state_text(key)][ident[2]]
        answer=next(a for a in rank.cache[key] if a.action==action)
        assert answer.outcome<=0
        scores[ident]=(0,int(answer.outcome<0))
    opponents=sorted(next(iter(first.values())))
    methods=["neutral","fraction","weighted","second"]
    groups={}
    summaries={}
    for m in methods:
        total=[]
        for i,k in enumerate(keys):
            pairs=[scores[i,m,o] for o in opponents]
            total.append([sum(p[j] for p in pairs)/len(pairs) for j in (0,1)])
        summaries[m]=[t[1] for t in total]
        groups[m]={o:[sum(scores[i,m,o][j] for i in range(len(keys))) for j in (0,1)] for o in opponents}
        groups[m]["total"]=[sum(groups[m][o][j] for o in opponents) for j in (0,1)]
        groups[m]["ci"]=bootstrap(summaries[m])
        groups[m]["advantage"]=bootstrap(summaries[m],summaries["neutral"])
        groups[m]["changes"]=sum(chosen[i,m]!=chosen[i,"neutral"] for i in range(len(keys)))
        print(m,groups[m]["total"],groups[m]["advantage"],flush=True)
    db.close()
    report=dict(methods=groups,seed=seed,split=SPLIT,revision=REV,roots=len(keys),
        positionHash=hashlib.sha256(" ".join(state_text(k) for k in keys).encode()).hexdigest(),
        chosen=len(chosen),first=len(first),second=len(last),hypotheses=len(scores),
        states=len(rank.cache),queries=rank.seen,run=watch.record())
    save(OUT/(tag+".json"),report)
    print(report["run"],flush=True)


if __name__=="__main__":
    run(sys.argv[1])
