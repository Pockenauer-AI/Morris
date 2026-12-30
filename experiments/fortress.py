"""Seat-swapped stress test versus exact graph play with draw pressure. No model selection."""
from common import OUT,ROOT,Watch,REV,save,state_text
from differential import Native,U16,U64,UINT,INT
from sample import START
from tablebase.egwy7 import Reader
from agents.pressure import Rank
from pairs import digest
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import json
import subprocess
import argparse


def position(api,moves):
    n=len(moves)
    keys,results=(U64*(n+1))(),(INT*(n+1))()
    clocks,visits=(UINT*(n+1))(),(UINT*(n+1))()
    rc=api.replay(START,50,3,(U16*n)(*moves),n,keys,results,clocks,visits)
    if rc!=0 or any(results[:n]):
        raise ValueError("Invalid history")
    return keys[n],results[n],clocks[n]


def game(api,db,watch,opening,seat,decide):
    path=opening["prefix"].copy()
    stats=Counter()
    rank=Rank(db,api,watch,cap=3000000)
    errors=[]
    recorded=[]
    k,over,clock=position(api,path)
    if state_text(k)!=opening["pos"]:
        raise ValueError("Wrong starting position")
    rank.fill([k])
    if max(a.outcome for a in rank.cache[k])!=0:
        raise ValueError("Opening value")
    while not over and len(path)<600:
        watch.check()
        if k>>56==seat:
            answer=decide(path)
            if (answer["pos"]!=state_text(k) or answer["clock"]!=clock or
                    not 1<=answer["nodes"]<=120000 or answer["ms"]>15000):
                raise ValueError("Player and judge disagree")
            rank.fill([k])
            choices=rank.cache[k]
            selected=next(a for a in choices if a.action==answer["move"])
            best=max(choices,key=lambda a:(a.outcome,-a.outcome*a.turns))
            if best.outcome>0:
                raise ValueError("Exact graph control surrendered value")
            stats["moves"]+=1
            stats["nodes"]+=answer["nodes"]
            stats["drawsSeen"]+=best.outcome==0
            stats["timeUs"]+=round(answer["ms"]*1000)
            if selected.outcome<best.outcome:
                stats["harm"]+=1
                errors.append(dict(ply=len(path),before=state_text(k),clock=clock,chosen=selected.action,
                                   forcedLoss=selected.turns,alternative=best.action,estimate=answer["score"],
                                   depth=answer["depth"],safe=sum(a.outcome==0 for a in choices),legal=len(choices)))
            recorded.append(answer)
        else:
            selected=rank.order(k,"weighted")[0]
            if selected.outcome<0:
                raise ValueError("Exact control lost graph value")
        path.append(selected.action)
        k,over,clock=position(api,path)
        if selected.key!=k:
            raise ValueError("Wrong successor")
    outcome=None if not over else 0 if over>2 else -1 if k>>56==seat else 1
    if outcome==1:
        raise ValueError("Impossible victory over exact graph control")
    stats[{None:"censored",0:"drawn",-1:"lost"}[outcome]]+=1
    stats["lookups"]+=rank.seen
    return dict(seat=seat,opening=opening["id"],moves=path,decisions=recorded,errors=errors,
                status=over,stats=dict(stats))


def run(trial,extension):
    watch=Watch(580,48<<20,950)
    api=Native()
    name="dev" if trial else "final"
    report=json.loads((ROOT/"configs/release-model.json").read_text())
    tag="fortress-test" if trial else "fortress"
    n=1 if trial else 8
    if extension:
        name,tag,n="extension","fortress-five",16
    if not trial:
        chosen=json.loads((OUT/"conclusion.json").read_text())["selected"]
        assert chosen==report["candidate"]
    inputs=OUT/(name+"-openings.json")
    assert digest(inputs)==json.loads((OUT/(name+"-openings-summary.json")).read_text())["digest"]
    openings=json.loads(inputs.read_text())[:n]
    proc=subprocess.Popen(["node","--max-old-space-size=160","experiments/player.mjs"],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8",cwd=ROOT)
    pool=ThreadPoolExecutor(max_workers=1)
    def ask(moves):
        if not proc.stdin or not proc.stdout:
            raise ValueError("Player unavailable")
        proc.stdin.write(json.dumps(moves)+"\n")
        proc.stdin.flush()
        return json.loads(pool.submit(proc.stdout.readline).result(timeout=18))
    outs=[]
    total=Counter()
    try:
        with Reader(mib=96) as db:
            for opening in openings:
                for seat in (0,1):
                    r=game(api,db,watch,opening,seat,ask)
                    total.update(r["stats"])
                    outs.append(r)
                    print(tag,r["opening"],seat,r["status"],len(r["moves"]),len(r["errors"]),flush=True)
                save(OUT/(tag+"-games.json"),outs)
        proc.stdin.close()
        if proc.wait(timeout=10):
            raise RuntimeError("Standalone player error")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        pool.shutdown()
    calls=[d for g in outs for d in g["decisions"]]
    report=dict(judge=REV,candidate=report["candidate"],openings=digest(inputs),n=n,games=len(outs),
                counts=dict(total),playerCpu=sum(calls[-1]["usage"].values())/1e6,
                peakRssKiB=max(r["peakRssKiB"] for r in calls),sha256=digest(OUT/(tag+"-games.json")),
                scoreBySeat=[dict(Counter(g["status"] for g in outs if g["seat"]==s)) for s in (0,1)],
                run=watch.record())
    save(OUT/(tag+".json"),report)
    print(report["counts"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    modes=p.add_mutually_exclusive_group()
    modes.add_argument("--trial",action="store_true")
    modes.add_argument("--extension",action="store_true")
    a=p.parse_args()
    run(a.trial,a.extension)
