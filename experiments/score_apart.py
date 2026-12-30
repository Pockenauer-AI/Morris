"""Score frozen decisions on the new buffered cohorts. No fitting or tuning."""
from common import OUT,ROOT,Watch,SPLIT,REV,save,state_text
from pairs import digest
from compare import read
from apart import CFG,ORDER,PLAN
from runbench import bounded
from labels import action_rows
from differential import Native
from tablebase.egwy7 import Reader
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json
import hashlib
import numpy as np
import argparse

NAMES=CFG["contenders"]
INPUTS=["configs/separation.json","configs/contenders.json","website/search.mjs","website/master.mjs",
        "experiments/apart.mjs","website/rules.mjs","website/parameters.mjs",
        "agents/three.mjs","agents/four.mjs","agents/five.mjs","agents/compact.mjs",
        "agents/practical.mjs","agents/value.mjs","agents/clock.mjs","agents/guard.mjs"]


def independent(data):
    # Stratified bootstrap, paired identical index draws across the four players.
    rng=np.random.default_rng(CFG["resamplingSeed"])
    starts=np.cumsum([0]+[CFG["counts"][s] for s in ORDER])
    assert starts[-1]==data.shape[0]
    means=[]
    for _ in range(CFG["bootstrap"]//250):
        sample=np.concatenate([rng.integers(a,b,(250,b-a))
                               for a,b in zip(starts[:-1],starts[1:])],axis=1)
        means.extend(data[sample].mean(axis=1))
    assert len(means)==CFG["bootstrap"]
    values=np.asarray(means)
    lo,hi=np.percentile(values,[2.5,97.5],axis=0)
    return [[float(mu),float(a),float(b)] for mu,a,b in zip(data.mean(axis=0),lo,hi)]


def study(jobs):
    record=read("apart-selection")
    assert record["protocol"]==digest(PLAN) and record["split"]==SPLIT
    assert record["blind"]==digest(OUT/"apart-blind.json")
    assert record["sources"]==digest(OUT/"apart-source.json")
    spec=dict(slots=record["blind"],sources={f:digest(ROOT/f) for f in INPUTS})
    token=hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()
    watch=Watch(1420,64<<20,900+220*jobs)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        running=[pool.submit(bounded,["node","--max-old-space-size=160","experiments/apart.mjs",
                 str(OUT),name,record["blind"],token],650,740) for name in NAMES]
        for r in running:
            r.result()
    watch.check()
    decisions={}
    timings={}
    boards=read("apart-blind")
    for name in NAMES:
        path=OUT/f"apart-{name}.jsonl"
        pieces=[json.loads(line) for line in path.read_text().splitlines()]
        picks=[]
        for piece in pieces:
            assert piece["offset"]==len(picks) and piece["token"]==token
            picks.extend(piece["actions"])
        assert len(picks)==len(boards)==1200 and all(0<a[1]<=CFG["nodes"] for a in picks)
        decisions[name]=[a[0] for a in picks]
        timings[name]=dict(cpuSeconds=sum(p["cpuSeconds"] for p in pieces),
                seconds=sum(p["elapsed"] for p in pieces),peakRssKiB=max(p["peakRssKiB"] for p in pieces),
                latenciesMs=(np.percentile([a[3] for a in picks],[50,95,100],method='higher')/1000).tolist(),
                nodes=sum(a[1] for a in picks),meanDepth=float(np.mean([a[2] for a in picks])),
                sha256=digest(path),node=pieces[0]["node"])
    sources=read("apart-source")
    assert [state_text(r["key"]) for r in sources]==boards
    assert [r["stratum"] for r in sources]==[s for s in ORDER for _ in range(CFG["counts"][s])]
    assert len(set(r["source"] for r in sources if r["source"]>=0))==800
    # Only now open the reference. All siblings are queried and every backup is checked.
    with Reader(mib=96) as db:
        truth=list(action_rows([r["key"] for r in sources],db,Native()))
    assert [r["pos"] for r in truth]==boards
    save(OUT/"apart-values.json",truth)
    panel={n:{s:Counter() for s in ['all',*ORDER]} for n in NAMES}
    drops=np.zeros((len(boards),len(NAMES)),dtype=np.int8)
    for i,(r,item) in enumerate(zip(truth,sources,strict=True)):
        for j,name in enumerate(NAMES):
            k=r["m"].index(decisions[name][i])
            y,t,w=r["y"][k],r["t"][k],r["w"]
            assert y<=w
            loss=int(y<w)
            drops[i,j]=loss
            for tag in ("all",item["stratum"]):
                c=panel[name][tag]
                c["n"]+=1
                c["harm"]+=loss
                c["progress"]+=int(y==w and r["d"]==t)
                c["drawLoss"]+=int(w==0 and y<0)
                c["winDraw"]+=int(w==1 and y==0)
                c["winLoss"]+=int(w==1 and y==-1)
                c["unique"]+=int(r["y"].count(w)==1)
                c["uniqueCorrect"]+=int(y==w and r["y"].count(w)==1)
    rates=independent(drops)
    deltas=independent(drops-drops[:,0:1])
    output=dict(token=token,inputs=spec,judge=REV,timing=timings,results=panel,
                nActions=sum(len(r["m"]) for r in truth),lossCI=dict(zip(NAMES,rates)),
                relativeToG12=dict(zip(NAMES,deltas)),labels=digest(OUT/"apart-values.json"),
                wdl=dict(Counter(r["w"] for r in truth)),run=watch.record(),
                review=digest(ROOT/"experiments/score_apart.py"))
    save(OUT/"apart-results.json",output)
    for name in NAMES:
        print(name,panel[name]["all"],output["relativeToG12"][name])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--jobs",type=int,choices=(1,2,3),default=2)
    study(p.parse_args().jobs)
