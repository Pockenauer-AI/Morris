"""Replay all difficulty games in the native match implementation."""
from common import OUT,Watch,save
from runbench import bounded
from sample import START
from differential import Native,U16,U64,UINT,INT
from pairs import digest
import sys
import json

w=Watch(640,64<<20,750)
tag=sys.argv[1]
if tag not in ("steps3","champion5","access"):
    raise ValueError("Unknown web difficulty study")
entry="experiments/access.mjs" if tag=="access" else "experiments/levels.mjs"
bounded(["node",entry,str(OUT),tag],600)
path=OUT/(tag+"-replays.json")
rows=json.loads(path.read_text())
stats=OUT/(tag+"-tiers.json")
summary=json.loads(stats.read_text())
api=Native()
for row in rows:
    n=len(row["moves"])
    keys,results=(U64*(n+1))(),(INT*(n+1))()
    clocks,visits=(UINT*(n+1))(),(UINT*(n+1))()
    rc=api.replay(START,50,3,(U16*n)(*row["moves"]),n,keys,results,clocks,visits)
    assert rc==0 and not any(results[:n]) and row["r"]==results[n] and (results[n] or n==600)
summary.update(checked=len(rows),sha256=digest(path),run=w.record())
save(stats,summary)
print("Replayed",len(rows),"games")
