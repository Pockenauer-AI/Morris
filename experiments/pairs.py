"""Constrained paired experiments. No training arrays or reader imports in the Node processes."""
from common import OUT,ROOT,resource_check,save
from runbench import bounded
import hashlib
import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

STUDY=json.loads((ROOT/"configs"/"study.json").read_text())
CONTROLS=["random","capture","craft","shallow","noisy","learned-policy","deeper","earlier"]
SOURCES=["website/rules.mjs","website/search.mjs","agents/three.mjs","training/infer.mjs",
         "training/features.mjs","experiments/candidates.mjs","experiments/arena.mjs",
         "agents/practical.mjs","agents/value.mjs","agents/structure.mjs"]


def configuration(stage):
    if stage=="check":
        return dict(candidates=["a24"],nodes=800,count=2,opponents=CONTROLS)
    if stage=="screen":
        return dict(candidates=["classic","linear","v24","a12","a24"],nodes=6000,count=12,opponents=CONTROLS)
    if stage in ("league","preleague"):
        trial=stage=="preleague"
        return dict(candidates=["s12-trap","a12-window"] if trial else [
            "classic-base","classic-reduce","linear-trap","a12-trap","a12-window",
            "g12-trap","g24-trap","s12-trap","s24-trap"],
            nodes=30000 if not trial else 3000,count=16 if not trial else 1,
            opponents=["deeper","earlier","peer"])
    if stage in ("duel","dueltest"):
        trial=stage=="dueltest"
        return dict(candidates=["a12-trap","classic-base"] if trial else [
            "classic-base","classic-exact","a12-base","a12-exact","a12-late","a12-trap",
            "a12-reduce","a12-pressure","a24-reduce","linear-reduce"],
            nodes=12000 if not trial else 3000,count=16 if not trial else 2,
            opponents=["noisy","deeper","earlier"])
    if stage=="final":
        cfg=json.loads((ROOT/"configs"/"contenders.json").read_text())
        assert cfg["count"]==32 and cfg["opponents"]==STUDY["pairedPanel"]
        return cfg
    raise ValueError(stage)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def specification(stage,identity):
    cfg=configuration(stage)
    if identity not in cfg["candidates"]:
        raise ValueError(identity)
    split="final" if stage=="final" else "dev"
    info=json.loads((OUT/(split+"-openings-summary.json")).read_text())
    assert info["seed"]==STUDY["finalOpenings" if split=="final" else "developmentOpenings"]["seed"]
    assert cfg["count"]<=info["count"]
    hashes={p:digest(ROOT/p) for p in SOURCES}
    model=identity.split("-")[0]
    if model!="classic":
        hashes[model]=digest(OUT/(model+"-8.bin"))
    for opponent,other_model in [("earlier","v24"),("learned-policy","p64")]:
        if opponent in cfg["opponents"]:
            hashes[other_model]=digest(OUT/(other_model+"-8.bin"))
    if stage=="final":
        if any(cfg["hashes"].get(k)!=h for k,h in hashes.items()):
            raise ValueError("Frozen contenders changed")
    result=dict(split=split,seed=info["seed"],digest=info["digest"],nodes=cfg["nodes"],
        maxPlies=STUDY["analysis"]["maxPlies"],candidate=identity,exact=identity!="classic",
        opponents=cfg["opponents"],count=cfg["count"],hashes=hashes,
        revision=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True,timeout=10).strip())
    if "-" in identity:
        kind=identity.split("-")[1]
        result["exact"]=kind!="base"
        if kind not in ("base","exact","late","reduce","window","trap","pressure"):
            raise ValueError("Unknown search variant")
        result["tuning"]=dict(model=model,reduce=2 if kind=="late" else int(kind in ("reduce","trap","window")),
                              aspiration=65 if kind=="window" else 0,
                              amount=35 if kind in ("trap","window") else 20 if kind=="pressure" else 0)
    result["token"]=hashlib.sha256(json.dumps({k:v for k,v in result.items() if k!="revision"},
                                            sort_keys=True).encode()).hexdigest()
    return result


def launch(stage,identity,seconds):
    spec=specification(stage,identity)
    file=stage+"-"+identity
    path=OUT/(file+"-spec.json")
    if path.exists():
        current=json.loads(path.read_text())
        if current["token"]!=spec["token"]:
            raise ValueError("Select a new ID for a changed study")
        spec=current
    else:
        save(path,spec)
    bounded(["node","--max-old-space-size=160","experiments/arena.mjs",str(OUT),file],seconds,950)
    print(file,"finished",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage")
    p.add_argument("--jobs",choices=(1,2,3),type=int,default=1)
    p.add_argument("--seconds",type=int,default=480)
    p.add_argument("--only",nargs="+")
    a=p.parse_args()
    resource_check(256<<20,800+250*a.jobs)
    names=a.only or configuration(a.stage)["candidates"]
    if len(set(names))!=len(names):
        raise ValueError("Repeated candidate")
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for runner in [ex.submit(launch,a.stage,id,a.seconds) for id in names]:
            runner.result()
