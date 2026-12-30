"""M2B bounded audits. No transfer and no training corpus."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import random
import shutil
import struct
import subprocess
import sys
import time

from malom_acquire import B, DB, ROOT, ART, INFO, KEY, REV, require, resources, save
import egwy
sys.path[:0] = [str(ROOT),str(ROOT/"tests")]
from tablebase import malom, egwy7
from test_malom import FIXTURES, reference, transform
from reference import State

M2A = ROOT/"build/teacher"
FAKE = B/"synthetic"
SEED = 632811
EVIDENCE = ROOT/"docs/research/m2b"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def emit(name,data):
    data.update(resources(), info=INFO, source=REV, key_sha256=KEY)
    save(B/(name+".json"),data)
    print(name,str({k:v for k,v in data.items() if not isinstance(v,(list,dict))})[:1250],flush=True)


def audit(task):
    resources(ram=640)
    if task in ("synthetic","three"):
        require(digest(M2A/"three.bin")=="23897697508c36d7c3866c8f26bc536ceb57567f23a4889070d94786f293415d","solve first")
    if task=="synthetic":
        FAKE.mkdir(exist_ok=True)
        shutil.copyfile(B/"std.secval", FAKE/"std.secval")
    if task=="samples":
        for name,sha in [("diff.bin","b2f64e57904555900f5f7b33c573f555228cc26f0ca14d880a8153773ec01ea7"),
                         ("diff.bin.witness.bin","382544c822bde62835be235bcd18d87c4017ac33d884913b6d33743673cb65ee")]:
            require(digest(M2A/"results"/name)==sha,"M2A replay input")
    report = json.loads(subprocess.check_output([B/"audit.exe",task,DB,egwy.DB],cwd=ROOT))
    if task=="samples":
        report.update(seed=SEED,sha256=digest(B/"families.txt"))
    emit(task,report)


def state(k):
    return State.parse(f"{k&0xffffff:06x}/{k>>24&0xffffff:06x}/{k>>48&15}{k>>52&15}/"+("b" if k>>56 else "w"))


def families():
    require(digest(B/"families.txt")=="c7d4a2f5d85c41d9588484bdf4f9d1fb7224bfbd2f132d807e3f05674c4c46f1","sample drift")
    groups = defaultdict(list)
    with (B/"families.txt").open() as f:
        for line in f:
            s,k,w = map(int,line.split())
            groups[s].append((k,w))
    return groups


def matches(k,got,want,kind):
    if got!=want:
        record = dict(key=k,position=state(k).text(),got=got,want=want,kind=kind)
        save(B/"first-failure.json",record)
        raise ValueError(str(record)[:500])


def raw_compare(path,db,keys):
    resources(ram=580)
    rows = db.batch(keys)
    lines = reference([f"Q {k}" for k in keys],path)
    require(len(lines)==len(keys),"native output count")
    for k,r,line in zip(keys,rows,lines):
        values = list(map(int,line.split()))
        expected = [r.sector,r.S,r.first,(r.raw&4095)-4096*((r.raw>>11)&1),
                    (r.raw>>12)-4096*(r.raw>>23),r.slot,r.r,(r.resolved>>12)-4096*(r.resolved>>23),
                    r.r,r.d,r.absolute]
        matches(k,expected,values,"native first/resolved")
        a=values[-1]
        w=(a==299)-(a==-299)
        matches(k,[r.error,r.wdl,r.dtm,r.rank],[0,w,values[-2] if w else -1,malom.NA if w else a],"native decode")
    return rows


def compare_moves(path,db,keys,totals):
    # VB code generates actions. The diagram oracle independently applies
    # each complete turn. Query every nonterminal resulting board upstream.
    lines=subprocess.check_output([B/"moves.exe"],input="".join(f"{k}\n" for k in keys).encode()).decode().splitlines()[40:]
    require(len(lines)==len(keys),"VB output count")
    children=defaultdict(set)
    requests=[]
    expected=[]
    for k,line in zip(keys,lines):
        status,v,actions=db.rank(k)
        matches(k,status,"ok","backup")
        matches(k,sorted(a.move for a in actions),sorted(map(int,line.split())),"VB moves")
        if not actions:
            totals["blocked"]+=1
            continue
        p=state(k)
        moves={m.code():m for m in p.turns()}
        matches(k,sorted(moves),sorted(a.move for a in actions),"diagram moves")
        req=[f"R {v.S} {len(actions)}"]
        for a in actions:
            q=p.after(moves[a.move])
            if q.status():
                matches(k,[a.child.wdl,a.child.dtm],[-1,0],"terminal")
                req.append("-300 0 0")
            else:
                r=db.query(q.key())
                matches(k,r.record(),a.child.record(),"child")
                children[r.sector].add(q.key())
                req.append(f"{r.S} {r.r} {r.d}")
        requests.append(" ".join(req))
        expected.append((k,[a.ultra for a in actions]+[a.strong for a in actions]+
                         [i for a in actions for i in (a.relative,a.second)]))
        require(all(a.safe and a.strong==0 for a in actions if not a.ultra),"unsafe preference")
        totals["complete"]+=1
        totals["actions"]+=len(actions)
        totals["unique_safe"]+=sum(a.safe for a in actions)==1
        totals["capture_available"]+=any(a.move>>10!=31 for a in actions)
        totals["branch_40_plus"]+=len(actions)>=40
        totals["last_placement"]+=p.white+p.black==1
    for s,ks in children.items():
        raw_compare(path,db,sorted(ks))
        totals["verified_child_probes"]+=len(ks)
    lines=reference(requests,path)
    require(len(lines)==len(expected),"native rank count")
    for (k,want),line in zip(expected,lines):
        matches(k,want,list(map(int,line.split())),"all tie groups and corrected pairs")


def differential(fake):
    path=FAKE if fake else DB
    t=time.monotonic()
    totals=Counter()
    sectors={}
    rng=random.Random(SEED)
    groups=families()
    if fake:
        groups={3300:[(k,0) for k,v in struct.iter_unpack("<Qh",(M2A/"three.bin").read_bytes())]}
    with malom.Reader(path) as db, egwy7.Reader(mib=8) as eg:
        for s,rows in sorted(groups.items()):
            if s==3300 and not fake:
                continue
            if db.query(rows[0][0]).error==3:
                require(all(db.query(k).error==3 and not w for k,w in rows),"mixed unsupported")
                totals["unsupported"]+=len(rows)
                continue
            local=Counter()
            for start in range(0,len(rows),8192):
                block=rows[start:start+8192]
                keys=[k for k,w in block]
                native=raw_compare(path,db,keys)
                other=eg.batch(keys)
                for (k,w),a,b in zip(block,native,other):
                    matches(k,[a.error,a.wdl,a.dtm],[b.error,b.wdl,b.dtm],"MTB1")
                    local["WDL"[1-a.wdl]]+=1
                    local["replay" if w else "setup"]+=1
                    local["black" if k>>56 else "white"]+=1
                    local["place" if s%100 else "fly" if s//1000==3 else "slide"]+=1
                    local["alias"]+=a.first!=a.slot
                    local["dtm50"]+=a.dtm>=50
            targets=rng.sample([k for k,w in rows],min(len(rows),128 if fake else 72))
            compare_moves(path,db,targets,local)
            totals.update(local)
            sectors[s]=local
            if len(sectors)%25==0:
                print(len(sectors),totals["complete"],round(time.monotonic()-t),flush=True)
                save(B/"progress.json",dict(totals=totals,sectors=sectors))
    n=totals["replay"]+totals["setup"]
    require(n>=100000 if fake else n>=200000 and totals["complete"]>=25000,"budget")
    emit("synthetic_diff" if fake else "differential",dict(synthetic=fake,seed=SEED,errors=0,
        families=n,seconds=time.monotonic()-t,coverage=sectors,sector_count=len(sectors),**totals))


def physical_three():
    count=0
    start=time.monotonic()
    with malom.Reader() as db:
        for i in range(0,210140,8192):
            keys=[db.inverse(3300,j) for j in range(i,min(i+8192,210140))]
            rows=raw_compare(DB,db,keys)
            count+=sum(r.first!=r.slot for r in rows)
    require(count==40514,"alias count")
    emit("physical_three",dict(families=169626,aliases=count,physical=210140,errors=0,
                              seconds=time.monotonic()-start))


def fixture_integrity():
    from malom_install import check, PureWindowsPath
    items={PureWindowsPath(e["Path"]).name:e for e in json.loads((ART/"archive.json").read_bytes())}
    names={"std.secval"}
    for text in FIXTURES:
        p=State.parse(text)
        for x in [p]+[p.after(m) for m in p.turns()]:
            if x.total(x.player)>=3:
                names.add(f"std_{x.board.count(x.player)}_{x.board.count(x.enemy)}_{x.reserve(x.player)}_{x.reserve(x.enemy)}.sec2")
    for n in names:
        check(DB/n,items[n])


def fixtures():
    fixture_integrity()
    counts=Counter()
    with malom.Reader() as db, egwy7.Reader() as eg:
        for text in FIXTURES:
            p=State.parse(text)
            if p.total(p.player)<3:
                require(db.query(p.key()).dtm==0,"terminal")
                continue
            k=p.key()
            variants=[]
            for i in range(16):
                q=(k>>48<<48) | transform(k&0xffffff,i) | transform(k>>24&0xffffff,i)<<24
                variants.append(q)
            raw_compare(DB,db,variants)
            compare_moves(DB,db,variants,counts)
            base=db.query(k)
            for x in variants:
                a,b=db.query(x),eg.query(x)
                matches(x,[a.slot,a.wdl,a.dtm,a.rank],[base.slot,b.wdl,b.dtm,base.rank],"symmetry")
        emit("fixtures",dict(inputs=FIXTURES,**counts))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("task",choices=["samples","synthetic","three","diff","synthetic_diff","fixtures","physical_three"])
    task=parser.parse_args().task
    if task in ("synthetic","samples","three"):
        audit(task)
    elif task=="physical_three":
        physical_three()
    elif task=="fixtures":
        fixtures()
    else:
        differential(task=="synthetic_diff")
