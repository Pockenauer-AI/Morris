"""Independent, paired comparison of the pressure term on the selected network."""
from common import OUT,ROOT,Watch,SPLIT,REV,family,partition,state_text,save,resource_check
from sample import START
from differential import Native
from apart import prior
from pairs import digest
from compare import read
from runbench import bounded
from tablebase.egwy7 import Reader
from concurrent.futures import ThreadPoolExecutor
from judge import judge,bootstrap
import argparse
import hashlib
import random
import json
import subprocess

PLAN=ROOT/"configs/pressure-check.json"
CFG=json.loads(PLAN.read_text())
TAGS=("direct","on","off")
FILES=["configs/pressure-check.json","experiments/preference.mjs","website/master.mjs",
       "website/rules.mjs","website/search.mjs","website/parameters.mjs","agents/compact.mjs",
       "agents/guard.mjs","agents/three.mjs","agents/four.mjs","agents/five.mjs","agents/clock.mjs",
       "agents/practical.mjs"]


def openings():
    path=OUT/"preference-openings.json"
    if path.exists():
        meta=read("preference-openings-summary")
        assert meta["digest"]==digest(path) and meta["plan"]==digest(PLAN)
        return meta
    watch=Watch(220,4<<20,1250)
    api=Native()
    used,history=prior(api,watch)
    for row in read("apart-source"):
        used[family(row["key"])]=row["key"]
    for mode in ("dev","final","audit","extension"):
        for o in read(mode+"-openings"):
            used[int(o["family"])]=None
    seed=CFG["seed"]
    attempts=0
    rng=random.Random(seed)
    panel=[]
    with Reader(mib=96) as db:
        while len(panel)<CFG["count"]:
            attempts+=1
            if attempts%100==0:
                watch.check()
            if attempts>45000:
                raise RuntimeError("Too many rejections")
            k=START
            moves=[]
            for _ in range(CFG["openingTurns"][len(panel)%8]):
                n=api.inspect(k)
                assert n>0
                takes=[j for j in range(n) if api.codes[j]>>10!=31]
                index=rng.choice(takes) if takes and rng.random()<.7 else rng.randrange(n)
                moves.append(api.codes[index])
                k=api.keys[index]
            f=family(k)
            if f in used or partition(f)!=CFG["split"]:
                continue
            v=db.batch([k],"block")[0]
            if v.error:
                raise ValueError("Missing or corrupt reference")
            if v.wdl!=0:
                continue
            used[f]=k
            panel.append(dict(id=len(panel),prefix=moves,pos=state_text(k),family=str(f)))
    save(path,panel)
    meta=dict(seed=seed,count=len(panel),split=SPLIT,revision=REV,attempts=attempts,
              digest=digest(path),plan=digest(PLAN),initialFamilies=history["families"],run=watch.record())
    save(OUT/"preference-openings-summary.json",meta)
    return meta


def launch(mode,size,meta):
    name="final-preference-"+mode
    spec=dict(candidate="preference-"+mode,variant=mode,split="preference",seed=meta["seed"],digest=meta["digest"],
              nodes=CFG["nodes"],small=CFG["opponentNodes"],maxPlies=CFG["maxPlies"],count=CFG["count"],
              opponents=["noPressure" if mode=="direct" else "G12-12000"],
              hashes={name:digest(ROOT/name) for name in FILES},
              g12=json.loads((ROOT/"configs/release-model.json").read_text())["sha256"],
              revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True,timeout=8).strip())
    spec["token"]=hashlib.sha256(json.dumps({k:v for k,v in spec.items() if k!="revision"},
                                            sort_keys=True).encode()).hexdigest()
    path=OUT/(name+"-spec.json")
    if path.exists():
        assert read(name+"-spec")["token"]==spec["token"]
    else:
        save(path,spec)
    bounded(["node","--max-old-space-size=150","experiments/preference.mjs",str(OUT),name,str(size)],
            140 if size==1 else 1160,750)


def run(trial,jobs):
    resource_check(45<<20,870+jobs*250)
    meta=openings()
    print("New positions",meta["count"],meta["attempts"],flush=True)
    size=1 if trial else CFG["count"]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        workers=[pool.submit(launch,mode,size,meta) for mode in TAGS]
        for x in workers:
            x.result()
    if trial:
        for mode in TAGS:
            rows=(OUT/f"final-preference-{mode}-games.jsonl").read_text().splitlines()
            assert len(rows)>=1 and len(json.loads(rows[0])["games"])==2
        return
    watch=Watch(160,20<<20,850)
    panels={}
    api=Native()
    with Reader(mib=96) as db:
        for mode in TAGS:
            panels[mode]=judge("final","preference-"+mode,db,api,watch)
    vectors=[[x["score"] for x in panels[k]["clusters"]] for k in ("on","off")]
    paired=None if any(None in v for v in vectors) else bootstrap(*vectors)
    print("Matched score effect",paired)
    save(OUT/"preference.json",dict(panels=panels,difference=paired,judge=REV,run=watch.record(),
                                   source=digest(ROOT/"experiments/preference.py")))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--trial",action="store_true")
    p.add_argument("--jobs",choices=(1,2,3),type=int,default=2)
    a=p.parse_args()
    run(a.trial,a.jobs)
