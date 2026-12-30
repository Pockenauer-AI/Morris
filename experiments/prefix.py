"""Verify every early reply of a deterministic standalone policy with M1 and egwy7."""
from common import OUT,ROOT,REV,Watch,save,state_text
from sample import START
from differential import Native
from tablebase.egwy7 import Reader
from runbench import bounded
from pairs import digest
from compare import read
from collections import Counter
import argparse
import subprocess


def audit(limit):
    watch=Watch(535,16<<20,900)
    tag="prefix-"+str(limit)
    bounded(["node","--max-old-space-size=150","experiments/prefix.mjs",str(OUT),str(limit)],465)
    record=read(tag+"-choices")
    lookup={int(k):v for k,v in record["byKey"].items()}
    assert len(lookup)==record["stats"]["positions"]
    api=Native()
    used=set()
    histories=[[],[]]
    positions={START}

    def explore(seat,k,path,his_moves):
        count=api.inspect(k)
        assert count>0
        successors={api.codes[i]:api.keys[i] for i in range(count)}
        assert len(successors)==count
        if k>>56!=seat:
            for m,child in successors.items():
                positions.add(child)
                explore(seat,child,path+[m],his_moves+1)
            return
        used.add(k)
        move,nodes,depth=lookup[k]
        assert 0<nodes<=120000 and depth>0 and move in successors
        child=successors[move]
        positions.add(child)
        line=path+[move]
        histories[seat].append((k,child,line))
        if his_moves<limit:
            explore(seat,child,line,his_moves)

    for color in (0,1):
        explore(color,START,[],0)
    assert used==set(lookup)
    assert list(map(len,histories))==record["stats"]["totals"]==([24,24] if limit==1 else [507,552])
    positions=sorted(positions)
    with Reader(mib=96) as db:
        raw=db.batch(positions,"block")
        assert len(raw)==len(positions) and all(not x.error and x.wdl in (-1,0,1) for x in raw)
        values={k:(x.wdl,x.dtm) for k,x in zip(positions,raw,strict=True)}
    assert values[START][0]==0
    summaries={}
    for seat in (0,1):
        groups={}
        for k,child,path in histories[seat]:
            before,d=values[k]
            after,t=values[child]
            after=-after
            assert after<=before
            group=groups.setdefault(len(path),dict(cases=Counter(),first=None))
            c=group["cases"]
            c["moves"]+=1
            c["atWin"]+=before==1
            c["atDraw"]+=before==0
            c["atLoss"]+=before==-1
            c["harm"]+=before!=after
            c["losing"]+=after==-1
            c["slowerWin"]+=before==after==1 and d!=t+1
            if after==-1 and group["first"] is None:
                group["first"]=dict(path=path,before=state_text(k),after=state_text(child),dtm=t)
        summaries["black" if seat else "white"]=groups
    files=["website/master.mjs","website/search.mjs","website/rules.mjs","website/parameters.mjs",
           "agents/practical.mjs","agents/compact.mjs","experiments/prefix.py","experiments/prefix.mjs"]
    summary=dict(summary=summaries,revision=subprocess.check_output(["git","rev-parse","HEAD"],text=True,timeout=10).strip(),
                 source={f:digest(ROOT/f) for f in files},nodes=record["stats"],judge=REV,keys=len(positions),
                 evidence=digest(OUT/(tag+"-choices.json")),run=watch.record())
    save(OUT/(tag+".json"),summary)
    print(summary["summary"],summary["nodes"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("limit",type=int,choices=(1,2))
    audit(p.parse_args().limit)
