"""Adversarial test of the fixed release player. No learning or move overrides."""
from common import OUT,ROOT,Watch,REV,save,state_text,family
from fortress import position,game
from sample import START
from tablebase.egwy7 import Reader
from agents.pressure import Rank
from pairs import digest
from compare import read
from differential import Native
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import subprocess
import json


def prefixes(api,db,watch,seat):
    # White answers with moves 1, 3, 5 and Black with 2, 4.
    # Generate only lines where BOTH sides had and kept the draw every turn.
    assert read("prefix-2")["evidence"]==digest(OUT/"prefix-2-choices.json")
    policy={int(k):v[0] for k,v in read("prefix-2-choices")["byKey"].items()}
    rank=Rank(db,api,watch,cap=600000)
    entries={START:[]}
    for t in range(6-seat):
        rank.fill(entries)
        children={}
        for k,path in entries.items():
            assert k>>56==t%2 and max(a.outcome for a in rank.cache[k])==0
            for arc in rank.ties(k):
                if t%2!=seat or arc.action==policy[k]:
                    children.setdefault(arc.key,path+[arc.action])
        entries=children
    rank.fill(entries)
    ordered=sorted(entries,key=lambda k:rank.score(k)[1:3],reverse=True)
    cases=[]
    seen=set()
    for k in ordered:
        f=family(k)
        if f in seen:
            continue
        seen.add(f)
        if len(cases)<8:
            cases.append(dict(id=1+len(cases),prefix=entries[k],pos=state_text(k)))
    assert len(cases)==8
    return cases,dict(keys=len(entries),families=len(seen),lookups=rank.seen)


def run():
    watch=Watch(430,24<<20,1150)
    api=Native()
    proc=subprocess.Popen(["node","--max-old-space-size=160","experiments/player.mjs"],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8",cwd=ROOT)
    pool=ThreadPoolExecutor(max_workers=1)

    def decide(line):
        proc.stdin.write(json.dumps(line)+"\n")
        proc.stdin.flush()
        return json.loads(pool.submit(proc.stdout.readline).result(timeout=18))

    games=[]
    groups=[]
    calls=[]
    try:
        with Reader(mib=96) as db:
            for seat in (0,1):
                cases,stats=prefixes(api,db,watch,seat)
                print(seat,stats,flush=True)
                for opening in [dict(id=0,prefix=[],pos=state_text(START))]+cases:
                    prefix=opening["prefix"]
                    early=[]
                    for i in range(seat,len(prefix),2):
                        check=decide(prefix[:i])
                        assert check["move"]==prefix[i] and check["clock"]==0 and 1<=check["nodes"]<=120000
                        early.append(check)
                    row=game(api,db,watch,opening,seat,decide)
                    row["decisions"]=early+row["decisions"]
                    assert [x["move"] for x in row["decisions"]]==row["moves"][seat::2]
                    assert row["status"]==position(api,row["moves"])[1]
                    calls.extend(row["decisions"])
                    print(seat,opening["id"],row["status"],len(row["moves"]),[e["ply"]+1 for e in row["errors"]],flush=True)
                    games.append(row)
                    save(OUT/"challenges-games.json",games)
                attacked=[g for g in games if g["seat"]==seat and g["opening"]>0]
                groups.append(dict(seat=seat,**stats,control=games[-9]["status"],
                                   outcomes=dict(Counter(g["status"] for g in attacked)),
                                   turns=[len(g["moves"]) for g in attacked],
                                   drops=[[e["ply"]+1 for e in g["errors"]] for g in attacked]))
        proc.stdin.close()
        if proc.wait(timeout=10):
            raise RuntimeError("Standalone player error")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        pool.shutdown()
    record=dict(controls=2,adversarial=16,seats=groups,judge=REV,decisions=len(calls),
                playerCpu=sum(calls[-1]["usage"].values())/1e6,nodes=sum(a["nodes"] for a in calls),
                peakRssKiB=max(r["peakRssKiB"] for r in calls),sha256=digest(OUT/"challenges-games.json"),
                source={f:digest(ROOT/f) for f in ("experiments/challenges.py","experiments/fortress.py",
                        "agents/pressure.py","experiments/player.mjs")},run=watch.record())
    save(OUT/"challenges.json",record)
    print(groups)


if __name__=="__main__":
    run()
