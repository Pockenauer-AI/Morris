"""Prospective 120k-vs-120k head-to-head confirmation. Not used to select the model."""
from common import OUT,ROOT,Watch,REV,save,resource_check
from pairs import digest
from compare import read,validate
from judge import judge
from runbench import bounded
from differential import Native
from tablebase.egwy7 import Reader
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import json
import subprocess

source=["website/master.mjs","website/parameters.mjs","agents/compact.mjs","agents/four.mjs",
        "agents/guard.mjs","experiments/confirm.mjs"]
rivals=["classic-reduce","linear-trap","a12-trap"]


def run(opponent,trial):
    cfg=validate()
    openings=read("audit-openings-summary")
    assert openings["count"]==32 and openings["seed"]==4639 and openings["partition"]==2
    assert digest(OUT/"audit-openings.json")==openings["digest"]
    key=("trial-" if trial else "confirm-")+opponent
    name="final-"+key
    spec=dict(candidate=key,split="audit",seed=4639,digest=openings["digest"],nodes=cfg["nodes"],
              maxPlies=600,opponents=[opponent],count=1 if trial else 32,hashes=cfg["hashes"]|
              {p:digest(ROOT/p) for p in source},
              revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True,timeout=10).strip())
    spec["token"]=hashlib.sha256(json.dumps({k:v for k,v in spec.items() if k!="revision"},
                                            sort_keys=True).encode()).hexdigest()
    path=OUT/(name+"-spec.json")
    if path.exists():
        if read(name+"-spec")["token"]!=spec["token"]:
            raise ValueError("Changed inputs")
    else:
        save(path,spec)
    bounded(["node","--max-old-space-size=160","experiments/confirm.mjs",str(OUT),name],
            130 if trial else 1400,850)


def play(trial,jobs):
    resource_check(90<<20,800+230*jobs)
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        for runner in [ex.submit(run,x,trial) for x in rivals]:
            runner.result()
    watch=Watch(180,40<<20,850)
    reports={}
    api=Native()
    combined=[]
    with Reader(mib=96) as db:
        for opponent in rivals:
            key=("trial-" if trial else "confirm-")+opponent
            result=judge("final",key,db,api,watch)
            reports[opponent]=result
            combined.append([x["score"] for x in result["clusters"]])
    from judge import bootstrap
    report=dict(opponents=reports,judge=REV,run=watch.record())
    if not any(x is None for group in combined for x in group):
        report["scoreCI"]=bootstrap([sum(s)/len(s) for s in zip(*combined,strict=True)])
    save(OUT/("trial-summary.json" if trial else "confirm-summary.json"),report)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--trial",action="store_true")
    p.add_argument("--jobs",choices=[1,2,3],default=1,type=int)
    args=p.parse_args()
    play(args.trial,args.jobs)
