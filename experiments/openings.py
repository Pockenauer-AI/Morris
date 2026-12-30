"""Generate reproducible drawn legal placement prefixes in the assigned F1 partition."""
from common import OUT,Watch,SPLIT,REV,ROOT,family,partition,state_text,save
from sample import START,load
from differential import Native
from tablebase.egwy7 import Reader
import argparse
import hashlib
import random
import json


def prefixes(mode):
    study=json.loads((ROOT/"configs"/"study.json").read_text())
    spec=study["finalOpenings" if mode=="final" else "developmentOpenings"]
    if mode in ("audit","extension"):
        spec={"seed":4639,"split":2,"families":32}
        if mode=="extension":
            extra=json.loads((ROOT/"configs/endgame-study.json").read_text())["freshCheck"]
            spec=dict(seed=extra["openingSeed"],split=extra["partition"],families=extra["pairs"])
        if not (OUT/"conclusion.json").is_file():
            raise ValueError("Confirm only after selection")
    if mode=="final" and not (ROOT/"configs"/"contenders.json").is_file():
        raise ValueError("Freeze contenders first")
    seed,split,count=spec["seed"],spec["split"],spec.get("families",16)
    rng=random.Random(seed)
    watch=Watch(90,8<<20)
    api=Native()
    used=set(load()["family"].tolist())
    used.update(load("active")["family"].tolist())
    if mode in ("final","audit","extension"):
        used.update(load("practice")["family"].tolist())
    if mode in ("audit","extension"):
        for key in (("dev","final","audit") if mode=="extension" else ("dev","final")):
            used.update(int(o["family"]) for o in json.loads((OUT/(key+"-openings.json")).read_text()))
    panel=[]
    attempts=0
    with Reader(mib=96) as db:
        while len(panel)<count:
            attempts+=1
            if attempts%100==0:
                watch.check()
            if attempts>15000:
                raise RuntimeError("Too many rejections")
            key=START
            moves=[]
            for ply in range(4+len(panel)%8):
                n=api.inspect(key)
                if n<=0:
                    raise RuntimeError("Illegal prefix")
                choices=list(range(n))
                takes=[i for i in choices if api.codes[i]>>10!=31]
                pick=rng.choice(takes if takes and rng.random()<.7 else choices)
                moves.append(api.codes[pick])
                key=api.keys[pick]
            f=family(key)
            if f in used or partition(f)!=split:
                continue
            value=db.batch([key],"block")[0]
            if value.error:
                raise ValueError("Missing opening")
            if value.wdl!=0:
                continue
            used.add(f)
            panel.append(dict(id=len(panel),prefix=moves,pos=state_text(key),family=str(f)))
    path=OUT/(mode+"-openings.json")
    save(path,panel)
    report=dict(count=len(panel),attempts=attempts,revision=REV,split=SPLIT,partition=split,seed=seed,
                digest=hashlib.sha256(path.read_bytes()).hexdigest(),run=watch.record())
    save(OUT/(mode+"-openings-summary.json"),report)
    print(report)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("dev","final","audit","extension"))
    prefixes(p.parse_args().mode)
