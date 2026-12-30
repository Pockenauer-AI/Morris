"""Finite opening strategy, separate from the learned agent. No data leaves OUT."""
from common import OUT,ROOT,Watch,REV,MASK,orient,transform,save
from pairs import digest
from differential import Native
from tablebase.egwy7 import Reader
from functools import lru_cache
from collections import Counter
import zlib
import struct
import argparse

BASE=1<<24


@lru_cache(maxsize=65536)
def orbit(b):
    return tuple(transform(b,s) for s in range(16))


def key(child):
    a,b,_,_=orient(child)
    x,y=orbit(a),orbit(b)
    low=min(x)
    return low*BASE+min(y[i] for i,t in enumerate(x) if t==low)


def raw(family,ply):
    a,b=divmod(family,BASE)
    white,black=(b,a) if ply%2 else (a,b)
    return white+(black<<24)+((9-(ply+1)//2)<<48)+((9-ply//2)<<52)+((ply%2)<<56)


def order(code):
    to=code>>5&31
    degree=2 if to%2 else 4 if 8<=to<16 else 3
    return (code>>10==31,-degree,to,code>>10)


def value(v):
    if v.error or v.wdl not in (-1,0,1) or (v.dtm<0)!=(v.wdl==0):
        raise ValueError("Missing or invalid exact value")
    return v.wdl,v.dtm


class Bits:
    def __init__(self):
        self.payload=bytearray()
        self.n=0
        self.entries=bytearray()

    def add(self,value,size):
        for i in range(size):
            if self.n%8==0:
                self.payload.append(0)
            self.payload[-1]|=((value>>i)&1)<<(self.n%8)
            self.n+=1

    def write(self,i,count):
        assert 0<=i<count
        self.entries.append(i)
        self.add(i>0,1)
        if i:
            self.add(i-1,(count-2).bit_length())

    def bytes(self,seat,n):
        return struct.pack("<4sBBI",b"OP01",seat,n,len(self.entries))+self.payload


def generate(db,api,watch,seat,n):
    archive=Bits()
    front={0:1}
    visits=[]
    ranks=bytearray()
    for ply in range(2*n+1-seat):
        watch.check()
        if len(front)>420000:
            raise RuntimeError("Frontier exceeds research budget")
        moved=ply%2==seat
        after=Counter()
        stats=Counter()
        layer=sorted(front)
        for start in range(0,len(layer),512):
            if start%8192==0:
                watch.check()
            group=layer[start:start+512]
            batch={}
            rows=[]
            for f in group:
                k=raw(f,ply)
                size=api.inspect(k)
                if size<=0:
                    raise ValueError("Unexpected terminal")
                legal=list(zip(api.codes[:size],api.keys[:size],strict=True))
                assert len(set(m for m,c in legal))==size
                stats['legal']+=size
                if not moved:
                    for m,c in legal:
                        after[key(c)]+=front[f]
                        stats['captureEdges']+=m>>10!=31
                else:
                    batch[k]=None
                    for m,c in legal:
                        batch[c]=None
                    rows.append((f,k,sorted(legal,key=lambda a:order(a[0]))))
            if not moved:
                continue
            labels=db.batch(list(batch),"block")
            info={k:value(v) for k,v in zip(batch,labels,strict=True)}
            stats['queries']+=len(info)
            for f,k,arcs in rows:
                w,d=info[k]
                values=[(-info[c][0],info[c][1]+1 if info[c][0] else -1) for m,c in arcs]
                assert w>=0 and max(values,key=lambda v:(v[0],-v[0]*v[1]))==(w,d)
                i=values.index((w,d))
                m,c=arcs[i]
                after[key(c)]+=front[f]
                archive.write(i,len(arcs))
                ranks.append(0 if not w else d+1)
                stats['exceptions']+=i>0
                stats['defaultHarm']+=values[0][0]<w
                stats['draw' if not w else 'win']+=1
                stats['captureEdges']+=m>>10!=31
                stats['ties']+=values.count((w,d))
        step=dict(ply=ply,own=moved,roots=len(front),paths=sum(front.values()),
                  next=len(after),nextPaths=sum(after.values()),**stats)
        print(seat,ply,len(front),len(after),step["nextPaths"],flush=True)
        visits.append(step)
        front=after
    payload=archive.bytes(seat,n)
    path=OUT/f"opening-{n}-{seat}.op1"
    path.write_bytes(payload)
    return dict(seat=seat,n=n,steps=visits,sha256=digest(path),bytes=len(payload),
                bits=archive.n,decisions=len(archive.entries),packedZlib=len(zlib.compress(payload,9)),
                ordinalZlib=len(zlib.compress(archive.entries,9)),rankZlib=len(zlib.compress(ranks,9)))


def main(n):
    watch=Watch(680,32<<20,1450)
    api=Native()
    with Reader(mib=96) as db:
        data=[generate(db,api,watch,s,n) for s in (0,1)]
    save(OUT/f"opening-{n}.json",dict(seats=data,run=watch.record(),judge=REV,
        source=digest(ROOT/"experiments/opening.py")))
    print([(d['decisions'],d['bytes'],d['ordinalZlib']) for d in data],watch.record())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("n",type=int,choices=(2,3,4,5,6))
    main(p.parse_args().n)
