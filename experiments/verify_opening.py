"""Independent coordinate oracle checks policy bytes, legality and graph boundary."""
from common import OUT,ROOT,Watch,REV,save
from reference import WIRE,WIRE_INDEX,NEAR,State
from tablebase.egwy7 import Reader
from pairs import digest
from functools import lru_cache
from collections import Counter
import hashlib
import struct
import argparse
import json


# Coordinate rotations and reflection, optionally exchanging inner/outer ring.
# No generator implementation or generated tables are used here.
def image(square,op):
    x,y=ord(square[0])-ord("d"),int(square[1])-4
    if op&1:
        x=-x
    for _ in range((op//2)%4):
        x,y=y,-x
    if op>=8:
        d=max(abs(x),abs(y))
        x,y=x*(4-d)//d,y*(4-d)//d
    return WIRE.index(chr(ord("d")+x)+str(4+y))


PERMS=tuple(tuple(image(s,op) for s in WIRE) for op in range(16))
assert len(set(PERMS))==16 and all(sorted(p)==list(range(24)) for p in PERMS)


@lru_cache(maxsize=65536)
def orbit(mask):
    used=[j for j in range(24) if mask>>j&1]
    return tuple(sum(2**p[j] for j in used) for p in PERMS)


def reduced(k):
    w,b=orbit(k%2**24),orbit(k//2**24%2**24)
    if k>=2**56:
        w,b=b,w
    a=min(w)
    return a*2**24+min(b[i] for i,v in enumerate(w) if a==v)


def state(index,t):
    a,b=divmod(index,2**24)
    white,black=(b,a) if t%2 else (a,b)
    cells="".join("w" if white>>i&1 else "b" if black>>i&1 else "." for i in WIRE_INDEX)
    return State(cells,9-(t+1)//2,9-t//2,"b" if t%2 else "w").validate()


def preference(m):
    return m.victim is None,-len(NEAR[m.target]),WIRE_INDEX[m.target],m.code()


class ReaderBits:
    def __init__(self,body):
        self.body=body
        self.i=0

    def choice(self,n):
        def read(k):
            bits=0
            for j in range(k):
                bits|=(self.body[self.i//8]>>(self.i%8)&1)<<j
                self.i+=1
            return bits
        r=1+read((n-2).bit_length()) if read(1) else 0
        if not 0<=r<n:
            raise ValueError("Invalid ordinal")
        return r


def verify(db,watch,ref,n,seat):
    binary=OUT/f"opening-{n}-{seat}.op1"
    assert digest(binary)==ref['sha256'] and binary.stat().st_size==ref["bytes"]
    blob=binary.read_bytes()
    assert blob[:6]==b"OP01"+bytes([seat,n])
    count=int.from_bytes(blob[6:10],"little")
    choices=ReaderBits(blob[10:])
    trace=hashlib.sha256()
    frontier={0:1}
    decisions,edges,queries,wins=0,0,0,0
    levels=[]
    for t in range(2*n+1-seat):
        watch.check()
        own=t%2==seat
        pending=Counter()
        ordered=sorted(frontier)
        for start in range(0,len(ordered),384):
            if start%(384*8)==0:
                watch.check()
            group=ordered[start:start+384]
            ids={}
            arcs=[]
            for index in group:
                board=state(index,t)
                assert index==reduced(board.key()) and board.phase()=="place"
                k=board.key()
                moves=board.turns()
                assert moves and len(set(moves))==len(moves)
                if own:
                    moves.sort(key=preference)
                    action=moves[choices.choice(len(moves))]
                    trace.update(struct.pack("<QH",index+(t<<48),action.code()))
                    moves=[action]
                    decisions+=1
                ids[k]=None
                children=[]
                for move in moves:
                    c=board.after(move).key()
                    ids[c]=None
                    pending[reduced(c)]+=frontier[index]
                    children.append(c)
                edges+=len(children)
                arcs.append((k,children))
            raw=db.batch(list(ids),"block")
            assert len(ids)==len(raw)
            queries+=len(raw)
            val={}
            for k,v in zip(ids,raw,strict=True):
                if v.error or v.wdl not in (-1,0,1) or (v.dtm<0)!=(v.wdl==0):
                    raise ValueError("Unavailable or inconsistent graph value")
                val[k]=(v.wdl,v.dtm)
            for k,children in arcs:
                w,d=val[k]
                assert w>=0 if own else w<=0
                wins+=int(own and w==1)
                results=[(-val[c][0],val[c][1]+1 if val[c][0] else -1) for c in children]
                assert max(results,key=lambda v:(v[0],-v[0]*v[1]))==(w,d)
                assert all(x>=0 if own else x<=0 for x,_ in results)
        counts=[len(frontier),sum(frontier.values()),len(pending),sum(pending.values())]
        assert counts==[ref["steps"][t][f] for f in ("roots","paths","next","nextPaths")]
        levels.append(counts)
        frontier=pending
        print(seat,t,*counts,flush=True)
    assert count==decisions==ref['decisions']
    assert choices.i==ref['bits'] and (choices.i+7)//8==len(choices.body)
    if choices.i%8:
        assert choices.body[-1]>>(choices.i%8)==0
    return dict(seat=seat,decisions=decisions,edges=edges,queries=queries,winning=wins,
                levels=levels,trace=trace.hexdigest(),sha256=ref['sha256'])


def main(n):
    watch=Watch(770,10<<20,1150)
    info=json.loads((OUT/f"opening-{n}.json").read_text())
    assert info["judge"]==REV
    with Reader(mib=96) as db:
        data=[verify(db,watch,info['seats'][s],n,s) for s in (0,1)]
    save(OUT/f"verified-{n}.json",dict(seats=data,run=watch.record(),judge=REV,
        source=digest(ROOT/"experiments/verify_opening.py"),oracle=digest(ROOT/"tests/reference.py")))
    print([(d['decisions'],d['edges']) for d in data],watch.record())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("n",type=int,choices=(2,3,4,5,6))
    main(p.parse_args().n)
