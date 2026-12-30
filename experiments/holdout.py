"""Frozen, position-only Node evaluation. No scorer sees game values while choosing."""
from common import OUT,ROOT,resource_check,save
from pairs import configuration,specification,digest
from runbench import bounded
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import json


def launch(name,mode,seconds,source,count):
    spec=specification(source,name)
    split=spec["split"]
    file=mode+"-"+name
    spec.update(rootFile=split,boards=count,boardsHash=digest(OUT/(split+"-blind.json")),
                code=digest(ROOT/"experiments/blind.mjs"))
    spec["token"]=hashlib.sha256(json.dumps({k:v for k,v in spec.items() if k!="revision"},
                                            sort_keys=True).encode()).hexdigest()
    dest=OUT/(file+"-spec.json")
    if dest.exists():
        if json.loads(dest.read_text())["token"]!=spec["token"]:
            raise ValueError("Checkpoint changed")
    else:
        save(dest,spec)
    bounded(["node","--max-old-space-size=160","experiments/blind.mjs",str(OUT),file],seconds,820)


def main(args):
    resource_check(256<<20,800+250*args.jobs)
    trial=args.stage=="rehearse"
    source,split,count=("preleague","dev",50) if trial else ("final","final",3600)
    config=configuration(source)
    roots=OUT/(split+"-roots.json")
    info=json.loads((OUT/(split+"-labels.json")).read_text())
    if digest(roots)!=info["hash"] or info["count"]<count:
        raise ValueError("Root receipt")
    boards=[row["pos"] for row in json.loads(roots.read_text())[:count]]
    if len(set(boards))!=count:
        raise ValueError("Repeated boards")
    save(OUT/(split+"-blind.json"),boards)
    names=config["candidates"]
    with ThreadPoolExecutor(max_workers=args.jobs) as ex:
        for runner in [ex.submit(launch,n,args.stage,args.seconds,source,count) for n in names]:
            runner.result()
    for name in names:
        bounded(["node","experiments/score-blind.mjs",str(OUT),args.stage+"-"+name],40)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=["rehearse","blind"])
    p.add_argument("--jobs",choices=[1,2,3],default=1,type=int)
    p.add_argument("--seconds",type=int,default=2000)
    main(p.parse_args())
