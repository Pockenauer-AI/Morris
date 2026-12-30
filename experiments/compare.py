"""Independent final report. Reads only committed checkpoints and the test key."""
from common import OUT,ROOT,Watch,save
from pairs import STUDY,configuration,digest
from collections import defaultdict
import argparse
import json
import numpy as np


def read(name):
    return json.loads((OUT/(name+".json")).read_text())


def validate():
    cfg=configuration("final")
    for f,h in cfg["hashes"].items():
        target=ROOT/f if "/" in f else OUT/(f+"-8.bin")
        if digest(target)!=h:
            raise ValueError(f"Freeze violated at {f}")
    return cfg


def performance(rows,name):
    tag="blind-"+name
    m=read(tag+"-scores")
    log=OUT/(tag+"-answers.jsonl")
    assert digest(log)==m["sha256"]
    assert m["spec"]["candidate"]==name and m["spec"]["boards"]==len(rows)
    picks=[a for b in log.read_text().splitlines() for a in json.loads(b)["rows"]]
    report={"metrics":m["metrics"]["all"]}
    errors=[]
    for row,pick in zip(rows,picks,strict=True):
        i=row["m"].index(pick[0])
        errors.append(int(row["w"]!=row["y"][i]))
    assert sum(errors)==report["metrics"]["harm"]
    if m["value"] is not None:
        table=np.asarray(m["value"])
        assert table.sum()==len(rows) and (table.sum(axis=1)>0).all()
        report.update(accuracy=np.trace(table)/table.sum(),
                      balancedAccuracy=(np.diag(table)/table.sum(axis=1)).mean())
    return report,errors


def paired(rows,errors,watch):
    """Resample witnessed games and synthetic sectors separately, keeping their row weights fixed."""
    spec=STUDY["analysis"]
    rng=np.random.default_rng(spec["seed"])
    names=list(errors)
    k=len(names)
    samples=np.zeros((spec["bootstrap"],k))
    actual=np.array(list(errors.values())).mean(axis=1)
    counts=[]
    for real in (True,False):
        grouped=defaultdict(list)
        for i,r in enumerate(rows):
            if (r["source"]>=0)==real:
                grouped[r["source"]].append(i)
        size=len(grouped)
        counts.append(size)
        x=np.array([[len(ids),*[sum(e[i] for i in ids) for e in errors.values()]] for ids in grouped.values()])
        for start in range(0,len(samples),64):
            batch=samples[start:start+64]
            z=x[rng.integers(size,size=(len(batch),size))].sum(axis=1)
            batch+=z[:,1:]/z[:,:1]*(x[:,0].sum()/len(rows))
            if start%1024==0:
                watch.check()
    intervals={}
    def interval(point,column):
        return [float(point),*np.percentile(column,[2.5,97.5]).tolist()]
    for i,name in enumerate(names):
        intervals[name]=interval(actual[i],samples[:,i])
        for j in range(i):
            intervals[name+" minus "+names[j]]=interval(actual[i]-actual[j],samples[:,i]-samples[:,j])
    return {"clusters":counts,"bootstrap":spec["bootstrap"],"seed":spec["seed"],"harm":intervals}


def choose(ranking,scores,weights):
    if any(v is None or not 0<=v<=1 for v in scores.values()):
        raise ValueError("Missing or censored match result")
    kept=[n for n in scores if scores[n]+.02+1e-10>=max(scores.values())]
    name=min(kept,key=lambda n:(ranking[n]["metrics"]["harm"],ranking[n]["metrics"]["winLoss"],weights[n]))
    return name,kept


def analyze(positions_only=False):
    watch=Watch(120,4<<20,800)
    cfg=validate()
    info=read("final-labels")
    assert digest(OUT/"final-roots.json")==info["hash"]
    rows=read("final-roots")
    assert len(rows)==3600
    details,errors,weights={},{},{}
    for name in cfg["candidates"]:
        details[name],errors[name]=performance(rows,name)
        weights[name]=0 if name.startswith("classic") else (OUT/(name.split("-")[0]+"-8.bin")).stat().st_size
    stats=paired(rows,errors,watch)
    summary={"groups":details,"paired":stats,"bytes":weights}
    for name,report in details.items():
        print(name,report,stats["harm"][name])
    if not positions_only:
        panel=read("final-panel")
        scores={}
        for name in cfg["candidates"]:
            result=panel["agents"][name]
            assert result["sha256"]==digest(OUT/("final-"+name+"-games.jsonl"))
            assert result["spec"]["nodes"]==cfg["nodes"]
            group=result["groups"]["all"]
            assert group["games"]==2*cfg["count"]*len(cfg["opponents"]) and not group["censored"]
            scores[name]=group["score"]
        selected,kept=choose(details,scores,weights)
        summary.update(selected=selected,shortlist=kept,scores=scores,
                       games=digest(OUT/"final-panel.json"),lock=digest(ROOT/"configs/contenders.json"))
        print("Selection",selected,kept,scores)
    summary["run"]=watch.record()
    save(OUT/("accuracy.json" if positions_only else "conclusion.json"),summary)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--positions-only",action="store_true")
    analyze(p.parse_args().positions_only)
