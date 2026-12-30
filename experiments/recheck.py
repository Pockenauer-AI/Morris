"""Re-adjudicate only after checking every retained trajectory for equivalence."""
from common import OUT,ROOT,Watch,REV,save
from compare import read,validate
from pairs import digest
from runbench import bounded
from judge import judge,bootstrap
from differential import Native
from tablebase.egwy7 import Reader
import subprocess
import json
import hashlib


def recheck(agent,original,coverage,watch,db,api):
    tag="matches" if agent=="g12" else "confirmation"
    old=original["spec"]
    assert old["nodes"]==120000
    moves=OUT/("final-"+old["candidate"]+"-games.jsonl")
    assert digest(moves)==original["sha256"]
    affected=set()
    changed=set()
    for key,i,seat,rival in coverage["diverged"]:
        if key==tag and rival in old["opponents"]:
            j=old["opponents"].index(rival)
            affected.add((i,j))
            changed.add((i,j,seat))
    candidate="five-"+agent
    file="final-"+candidate
    inputs=coverage["sources"]
    for path,sha in inputs.items():
        assert digest(ROOT/path)==sha
    hashes=old["hashes"]|inputs|{s:digest(ROOT/s) for s in ("experiments/recheck.mjs","experiments/recheck.py")}
    spec=old|dict(candidate=candidate,hashes=hashes,prior=old["token"],affected=sorted(affected),
                  revision=subprocess.check_output(["git","rev-parse","HEAD"],text=True,timeout=10).strip())
    spec["token"]=hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()
    save(OUT/(file+"-spec.json"),spec)
    bounded(["node","--max-old-space-size=180","experiments/recheck.mjs",str(OUT),file],420,900)
    played=read(file+"-played")
    replacements={r["pair"]:r["games"] for r in played["rows"]}
    assert len(affected)==len(replacements)
    changes=[]
    rows=[]
    for line in moves.read_text().splitlines():
        pair=json.loads(line)
        assert pair["spec"]==old["token"] and pair["revision"]==old["revision"]
        i,j=map(int,pair["pair"].split("-"))
        renewed=replacements.get(pair["pair"])
        if renewed:
            for a,b in zip(pair["games"],renewed,strict=True):
                assert a["seat"]==b["seat"] and a["seed"]==b["seed"] and a["opponent"]==b["opponent"]
                different=a["moves"]!=b["moves"]
                assert different==((i,j,b["seat"]) in changed)
                if different:
                    ply=next(n for n,(x,y) in enumerate(zip(a["moves"],b["moves"])) if x!=y)
                    changes.append([i,j,b["seat"],ply,a["wdl"],b["wdl"]])
        rows.append(dict(spec=spec["token"],revision=spec["revision"],pair=pair["pair"],
                         retained=not renewed,games=renewed or pair["games"]))
    assert len(changes)==len(changed)
    for name,data in [("games",rows),("timing",[played["timing"]])]:
        (OUT/(file+"-"+name+".jsonl")).write_text("".join(json.dumps(r)+"\n" for r in data))
    output=judge("final",candidate,db,api,watch)
    return {k:v for k,v in output.items() if k not in ("spec","clusters","latencyMs")}|dict(
        changes=changes,spec=spec["token"],source=original["sha256"],
        retainedPairs=len(rows)-len(affected),scores=[c["score"] for c in output["clusters"]])


if __name__=="__main__":
    watch=Watch(1550,96<<20,1150)
    validate()
    coverage=read("coverage-five")
    assert not coverage["stress"]["changed"],"Rerun the separate oracle control"
    originals=read("confirm-summary")["opponents"]
    api=Native()
    out={}
    with Reader(mib=96) as db:
        test=read("final-panel")["agents"]["g12-trap"]
        out["g12"]=recheck("g12",test,coverage,watch,db,api)
        for tag,r in originals.items():
            out[tag]=recheck("confirm-"+tag,r,coverage,watch,db,api)
    all_scores=list(zip(*(out[k]["scores"] for k in originals),strict=True))
    out["pooled"]=bootstrap([sum(s)/len(s) for s in all_scores])
    out.update(judge=REV,run=watch.record())
    save(OUT/"recheck-five.json",out)
