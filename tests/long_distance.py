"""Follow one decreasing-distance witness from the unique maximum physical value.

Full install only. The root is a synthetic setup, not an opening witness.
The fixed path is a recurrence check, not an opponent or a match claim.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys
from reference import State, Game

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tablebase"))
from egwy7 import Reader, REV

if not __debug__:
    raise RuntimeError("run without -O")

with Reader() as db:
    root=db.raw(2256,40939335)
    assert (root["raw"],root["dtm"],root["wdl"],root["key"])==(207,206,-1,"0x002242c0a0941200")
    game=Game(State.parse("941200/42c0a0/22/w"))
    trace=bytearray()
    maxquiet=draw_ply=0
    visited=set()
    for ply in range(207):
        p=game.state
        key=p.key()
        assert key not in visited
        visited.add(key)
        ev=db.evaluate(key)
        v=ev["root"]
        assert ev["status"]=="ok" and v["dtm"]==206-ply and v["wdl"]==(-1 if ply%2==0 else 1)
        if ply==206:
            assert game.status() in (1,2) and not ev["actions"]
            break
        legal={t.code():t for t in p.turns()}
        assert len(legal)==len(ev["actions"]) and set(legal)=={a["code"] for a in ev["actions"]}
        options=[a for a in ev["actions"] if a["distance_optimal"]]
        assert options and all(a["child"]["dtm"]==205-ply for a in options)
        word=min(a["code"] for a in options)
        trace.extend(struct.pack("<H",word))
        game=game.play(legal[word])
        maxquiet=max(maxquiet,game.quiet)
        if not draw_ply and game.quiet>=50 and not game.status():
            draw_ply=ply+1
    print(json.dumps(dict(revision=REV,start=root["key"],plies=len(trace)//2,
                          terminal=game.status(),end=game.state.text(),max_quiet=maxquiet,
                          first_quiet_draw=draw_ply or None,move_sha256=hashlib.sha256(trace).hexdigest())))
