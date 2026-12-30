"""Replay all logged turns through the M1 ABI and adjudicate graph quality off-line."""
from common import OUT,Watch,REV,save,state_text,partition,family
from sample import START
from differential import Native,U16,U64,INT,UINT
from tablebase.egwy7 import Reader
from pairs import configuration,STUDY,digest
from collections import Counter,defaultdict
import argparse
import json
import numpy as np


def replay(api,g,opening,limit):
    prefix=opening["prefix"]
    moves=prefix+g["moves"]
    n=len(moves)
    keys,results=(U64*(n+1))(),(INT*(n+1))()
    clocks,visits=(UINT*(n+1))(),(UINT*(n+1))()
    rc=api.replay(START,50,3,(U16*n)(*moves),n,keys,results,clocks,visits)
    if rc!=0 or any(results[:n]) or g["status"]!=results[n] or (not results[n] and n!=limit):
        raise ValueError("Invalid or truncated game")
    start=len(prefix)
    if (state_text(keys[start])!=opening["pos"] or str(family(keys[start]))!=opening["family"] or
            state_text(keys[n])!=g["last"] or any(len(g[k])!=n-start
              for k in ("times","nodes","depth","probes","searchScores"))):
        raise ValueError("Replay or timing mismatch")
    wdl=None if not results[n] else 0 if results[n]>2 else -1 if keys[n]>>56==g["seat"] else 1
    if wdl!=g["wdl"]:
        raise ValueError("Result mismatch")
    return keys[start:],clocks[start:]


def bootstrap(a,b=None):
    spec=STUDY["analysis"]
    x=np.array(a,dtype=float)
    if b is not None:
        x=x-np.array(b,dtype=float)
    if not np.isfinite(x).all():
        return None
    samples=np.random.default_rng(spec["seed"]).choice(x,(spec["bootstrap"],len(x)))
    lo,hi=np.percentile(samples.mean(axis=1),[2.5,97.5])
    return [float(x.mean()),float(lo),float(hi)]


def group(stats):
    c=Counter()
    for x in stats:
        c.update(x)
    c.update({k:0 for k in ("won","drawn","lost","censored","harm","wonFromWin","acquiredWin","conceded","lostDraw")})
    c["score"]=(c["won"]+.5*c["drawn"])/len(stats) if not c["censored"] else None
    c["nonloss"]=(c["won"]+c["drawn"])/len(stats) if not c["censored"] else None
    return dict(c)


def judge(stage,agent,db,api,watch):
    name=stage+"-"+agent
    spec=json.loads((OUT/(name+"-spec.json")).read_text())
    path=OUT/(spec["split"]+"-openings.json")
    assert digest(path)==spec["digest"]
    openings=json.loads(path.read_text())
    assert all(partition(int(o["family"]))==(2 if stage=="final" else 1) for o in openings)
    traces=OUT/(name+"-games.jsonl")
    games=[]
    seen=set()
    for line in traces.read_text().splitlines():
        pair=json.loads(line)
        if pair["spec"]!=spec["token"] or pair["revision"]!=spec["revision"] or len(pair["games"])!=2:
            raise ValueError("Changed play protocol")
        for g in pair["games"]:
            i=g["opening"]
            j=spec["opponents"].index(g["opponent"])
            ident=(i,j,g["seat"])
            if (i<0 or i>=spec["count"] or g["seat"] not in (0,1) or ident in seen
                    or pair["pair"]!=f"{i}-{j}" or g["seed"]!=spec["seed"]*104729+i*15401+j*7901):
                raise ValueError("Pair discrepancy")
            seen.add(ident)
            games.append((g,*replay(api,g,openings[i],spec["maxPlies"])))
    if len(seen)!=2*spec["count"]*len(spec["opponents"]):
        raise ValueError("Missing game")
    keys=list(dict.fromkeys(key for _,path,_ in games for key in path))
    lookup={}
    for i in range(0,len(keys),16384):
        part=keys[i:i+16384]
        for k,r in zip(part,db.batch(part,"block"),strict=True):
            if r.error or r.wdl not in (-1,0,1) or (r.wdl==0)!=(r.dtm<0):
                raise ValueError("Missing graph score")
            lookup[k]=(r.wdl,r.dtm)
        watch.check()
    groups=defaultdict(list)
    latency=[];errors=[]
    for g,path,clocks in games:
        if lookup[path[0]][0]!=0:
            raise ValueError("Not a drawn opening")
        seat=g["seat"]
        stats=Counter(games=1)
        stats[{1:"won",0:"drawn",-1:"lost",None:"censored"}[g["wdl"]]]+=1
        stats[("cap","material","block","repetition","clock")[g["status"]]]+=1
        for ply,(a,b) in enumerate(zip(path,path[1:])):
            wa,da=lookup[a]
            wb,dbeta=lookup[b]
            after=-wb
            if after>wa:
                raise ValueError("Wrong orientation or corrupt transition")
            if a>>56!=seat:
                stats["opponentHarm"]+=int(after<wa)
                stats["opponentTurns"]+=1
                continue
            if not (0<g["nodes"][ply]<=spec["nodes"]) or g["times"][ply]<0:
                raise ValueError("Budget")
            stats["moves"]+=1
            stats["nodes"]+=g["nodes"][ply]
            stats["depth"]+=g["depth"][ply]
            stats["probes"]+=g["probes"][ply]
            latency.append(g["times"][ply])
            stats["microseconds"]+=g["times"][ply]
            if wa==1:
                if not stats["acquiredWin"]:
                    stats["acquiredWin"]=1
                    stats["wonFromWin"]=int(g["wdl"]==1)
                stats["winningTurns"]+=1
                stats["fastest"]+=int(after==1 and da==dbeta+1)
                stats["conceded"]+=int(after<1)
            elif wa==0:
                stats["drawTurns"]+=1
                stats["lostDraw"]+=int(after<0)
            else:
                stats["losingTurns"]+=1
                stats["delayed"]+=int(after==-1 and da==dbeta+1)
            if wa>after:
                stats["harm"]+=1
                stats["double"]+=int(wa-after==2)
                stats["placingHarm" if a>>48&15 else "movingHarm"]+=1
                errors.append(dict(opening=g["opening"],seat=seat,opponent=g["opponent"],pos=state_text(a),
                                   ply=ply,move=g["moves"][ply],clock=clocks[ply],before=wa,after=after,
                                   dtm=da,score=g["searchScores"][ply],outcome=g["wdl"]))
        stats["flawless"]=int(not stats["harm"])
        stats["drawIntact"]=int(not stats["lostDraw"] and stats["drawTurns"]>0)
        stats["drawSeen"]=int(stats["drawTurns"]>0)
        for k in ("all",g["opponent"],"black" if seat else "white",str(g["opening"])):
            groups[k].append(stats)
    save(OUT/(name+"-errors.json"),errors)
    per={k:group(v) for k,v in groups.items()}
    clusters=[per.pop(str(i)) for i in range(spec["count"])]
    scores=[x["score"] for x in clusters]
    timing=[json.loads(line) for line in (OUT/(name+"-timing.jsonl")).read_text().splitlines()]
    result=dict(spec=spec,sha256=digest(traces),uniqueReviewKeys=len(lookup),groups=per,clusters=clusters,
        latencyMs=(np.percentile(latency,[50,95,99,100],method="higher")/1000).tolist(),
        scoreCI=bootstrap(scores),timing=timing)
    c=per["all"]
    print(agent,c["won"],c["drawn"],c["lost"],c["censored"],"errors",c["harm"],"/",c["moves"],
          "converted",c["wonFromWin"],"/",c["acquiredWin"],"score",result["scoreCI"],flush=True)
    return result


def study(stage):
    watch=Watch(360,64<<20,950)
    api=Native()
    report=dict(judge=REV,stage=stage,agents={},differences={})
    with Reader(mib=96) as db:
        for agent in configuration(stage)["candidates"]:
            r=judge(stage,agent,db,api,watch)
            for name,other in report["agents"].items():
                report["differences"][agent+" minus "+name]=bootstrap(
                    [c["score"] for c in r["clusters"]],[c["score"] for c in other["clusters"]])
            report["agents"][agent]=r
    report["run"]=watch.record()
    save(OUT/(stage+"-panel.json"),report)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("stage")
    study(p.parse_args().stage)
