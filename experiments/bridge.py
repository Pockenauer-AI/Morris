"""Replay and score a frozen OP01 counterfactual. No selection on this panel."""
from common import OUT,ROOT,Watch,REV,save,state_text,family
from sample import START
from tablebase.egwy7 import Reader
from differential import Native
from pairs import digest
from judge import replay,group
from collections import Counter,defaultdict
import argparse
import hashlib
import json
import subprocess
import time
import numpy as np

cfg=json.loads((ROOT/"configs/opening-study.json").read_text())
sources=["configs/opening-study.json","docs/research/campaign/opening.json","experiments/bridge.mjs",
         "agents/opening.mjs","agents/practical.mjs","agents/compact.mjs","agents/three.mjs","agents/four.mjs",
         "agents/five.mjs","agents/clock.mjs","agents/guard.mjs","website/parameters.mjs",
         "website/master.mjs","website/rules.mjs","website/search.mjs"]
files={name:digest(ROOT/name) for name in sources}
token=hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()


def play(size,watch,jobs):
    remaining=cfg["variants"].copy()
    active=[]
    try:
        while remaining or active:
            watch.check()
            while remaining and len(active)<jobs:
                n=remaining.pop(0)
                active.append(subprocess.Popen(["node","--max-old-space-size=255","experiments/bridge.mjs",
                                               str(OUT),str(n),str(size),token],cwd=ROOT))
            for p in list(active):
                rc=p.poll()
                if rc is not None:
                    active.remove(p)
                    if rc:
                        raise RuntimeError("Standalone variant failed")
            if active:
                time.sleep(.6)
    finally:
        for p in active:
            if p.poll() is None:
                p.kill()
            p.wait()


def ci(scores):
    if any(v is None for v in scores):
        return None
    samples=np.random.default_rng(cfg["bootstrapSeed"]).choice(scores,(cfg["bootstrap"],len(scores)))
    return [float(np.mean(scores)),*np.percentile(samples.mean(axis=1),[2.5,97.5]).tolist()]


def check(n,db,api,watch,size):
    source=OUT/f"opening-play-{n}.jsonl"
    groups=[json.loads(line) for line in source.read_text().splitlines()]
    statsfile=OUT/f"opening-times-{n}.jsonl"
    timing=[json.loads(line) for line in statsfile.read_text().splitlines()]
    assert len(groups)>=size and all(d["token"]==token for d in timing)
    assert [(i["restart"],i["count"]) for i in timing]==list(zip([0]+[r["count"] for r in timing[:-1]],
                                                                       [r["count"] for r in timing]))
    assert timing[-1]["count"]==len(groups)
    initial=dict(prefix=[],pos=state_text(START),family=str(family(START)))
    data=defaultdict(list)
    unique=set()
    early=set()
    costs=[]
    for j,g in enumerate(groups[:size]):
        assert g["group"]==j and g["token"]==token and len(g["games"])==4
        for index,x in enumerate(g["games"]):
            s=x["seat"]
            assert s==index%2 and x["opponent"]==cfg["opponents"][index//2]
            assert x["seed"]==cfg["seed"]+j*100003+(index//2)*7919
            keys,_=replay(api,x,initial,cfg["cap"])
            unique.add((s,tuple(x["moves"])))
            early.add((s,tuple(x["moves"][:12])))
            assert all(1<=k<=120000 for k in x["nodes"])
            raw=db.batch(keys,"block")
            assert len(raw)==len(keys) and raw[0].wdl==0
            if any(r.error or r.wdl not in (-1,0,1) or (r.wdl==0)!=(r.dtm<0) for r in raw):
                raise ValueError("Invalid graph label")
            c=Counter(games=1)
            c[{1:"won",0:"drawn",-1:"lost",None:"censored"}[x["wdl"]]]+=1
            for t,(a,b) in enumerate(zip(raw,raw[1:])):
                after=-b.wdl
                assert a.wdl>=after
                if t%2!=s:
                    c["opponentHarm"]+=after<a.wdl
                    continue
                stored=bool(n and t<2*n+1-s)
                c["stored"]+=stored
                if stored:
                    assert x["nodes"][t]==1 and a.wdl>=0 and after==a.wdl
                    assert not after or a.dtm==b.dtm+1
                c["moves"]+=1
                c["nodes"]+=x["nodes"][t]
                c["microseconds"]+=x["times"][t]
                costs.append(x["times"][t])
                if a.wdl==1:
                    if not c["acquiredWin"]:
                        c["acquiredWin"]=1
                        c["wonFromWin"]=int(x["wdl"]==1)
                    c["conceded"]+=after!=1
                    c["fastest"]+=after==1 and a.dtm==b.dtm+1
                elif a.wdl==0:
                    c["drawTurns"]+=1
                    c["lostDraw"]+=after<0
                if after<a.wdl:
                    c["harm"]+=1
                    c["beforeSwitch" if t<13-s else "afterSwitch"]+=1
                    c["double"]+=a.wdl-after==2
            c["flawless"]=int(not c["harm"])
            for name in ("all",x["opponent"],"white" if not s else "black",str(j)):
                data[name].append(c)
        watch.check()
    results={k:group(v) for k,v in data.items()}
    clusters=[results.pop(str(j))["score"] for j in range(size)]
    return dict(groups=results,clusters=clusters,scoreCI=ci(clusters),distinct=len(unique),
                distinct12=len(early),timing=timing,sha256=digest(source),
                latencyMs=(np.percentile(costs,[50,95,100],method="higher")/1000).tolist())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--trial",action="store_true")
    p.add_argument("--jobs",default=2,type=int,choices=(1,2,3))
    args=p.parse_args()
    size=1 if args.trial else cfg["groups"]
    watch=Watch(285 if args.trial else 1560,64<<20,1150+230*args.jobs)
    play(size,watch,args.jobs)
    api=Native()
    with Reader(mib=96) as db:
        stats={str(n):check(n,db,api,watch,size) for n in cfg["variants"]}
    for n,r in stats.items():
        t=r["groups"]["all"]
        print(n,t["won"],t["drawn"],t["lost"],t["censored"],t["harm"],t["moves"],flush=True)
        if n!="0":
            r["differenceFrom0"]=ci([None if a is None or b is None else a-b
                                     for a,b in zip(r["clusters"],stats["0"]["clusters"],strict=True)])
    save(OUT/("bridge-trial.json" if args.trial else "bridge.json"),
        dict(stats=stats,inputs=files,token=token,judge=REV,scoring=digest(ROOT/"experiments/bridge.py"),
             run=watch.record()))
