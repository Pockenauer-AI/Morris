"""Independent of the archive. Stress the native generator and corrected ordering."""
import ctypes as c
from collections import Counter
import random
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from m2b import B, ROOT, SEED, emit, families, matches, reference, resources, require


def moves():
    dll=c.CDLL(str(ROOT/"build/Release/morris_api.dll"))
    probe=dll.morris_probe_v1
    u=c.c_uint64
    probe.argtypes=[u,c.POINTER(c.c_uint16),c.POINTER(u),c.c_int,c.POINTER(c.c_int),c.POINTER(c.c_int)]
    codes,child,status,phase=(c.c_uint16*324)(),(u*324)(),c.c_int(),c.c_int()
    counts=Counter()
    keys=[(k,w) for s,rows in families().items() for k,w in rows]
    example=None
    for i in range(0,len(keys),4096):
        group=keys[i:i+4096]
        lines=subprocess.check_output([B/"moves.exe"],input="".join(f"{k}\n" for k,w in group).encode()).decode().splitlines()[40:]
        require(len(lines)==len(group),"VB group")
        for (k,w),line in zip(group,lines):
            n=probe(k,codes,child,324,status,phase)
            require(n>=0,"M1 probe")
            a,b=sorted(codes[:n]),sorted(map(int,line.split()))
            if a!=b:
                side=k>>56
                other=k>>(24*(1-side))&0xffffff
                if other or w or set(b)-set(a):
                    matches(k,a,b,"moves")
                counts["no_victim_differences"]+=1
                if example is None:
                    example=dict(key=k,missing=sorted(set(a)-set(b)))
            else:
                counts["matched"]+=1
                counts["turns"]+=n
                counts["replay"]+=w
    return dict(counts,example=example)


def ordering():
    rng=random.Random(SEED)
    values=[int(row.split()[-1]) for row in (B/"std.secval").read_text().splitlines()[3:]]
    stable=[int(row.split()[-1]) for row in (B/"std.secval").read_text().splitlines()[3:] if row.split()[2:4]==["0","0"]]
    counts=Counter()
    for block in range(25):
        lines=[]
        expected=[]
        for i in range(1000):
            s=rng.choice(values)
            children=[]
            ultra=[]
            strong=[]
            for j in range(24):
                C=rng.choice(values)
                a=rng.choice([299,-299,rng.choice(stable),C,-s,0])
                r=a-C
                d=rng.randrange(1,151) if abs(a)==299 else rng.randrange(-16 if r else 0,17)
                if j==23:
                    C,r,d=children[0]
                    a=C+r
                children.append((C,r,d))
                q=a+s
                t=1+(d if q*r>0 else -d if q*r<0 else 0)
                counts["flip" if q*r<0 else "reset" if q*r==0 else "keep"]+=1
                ultra.append((-q,t))
                strong.append((-a if abs(a)==299 else 0,t))
            lines.append(f"R {s} 24 "+" ".join(f"{C} {r} {d}" for C,r,d in children))
            def groups(items):
                order=[(x,-y if x>0 else y if x<0 else 0) for x,y in items]
                levels=sorted(set(order),reverse=True)
                return [levels.index(x) for x in order]
            expected.append(groups(ultra)+groups(strong)+[n for pair in ultra for n in pair])
        rows=reference(lines)
        require(len(rows)==len(lines),"missing rankings")
        for row,e in zip(rows,expected):
            require(list(map(int,row.split()))==e,"GUI comparison")
            counts["synthetic_lists"]+=1
    return counts


if __name__=="__main__":
    resources()
    t=time.monotonic()
    emit("source_tests",dict(seed=SEED,**moves(),**ordering(),seconds=time.monotonic()-t))
