"""Run local qualification stages. Outputs stay under ignored build/teacher/results."""
import argparse
import array
import bisect
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import statistics
import struct
import subprocess
import sys

import egwy
from egwy import DB, ROOT, REV, save

BIN = ROOT / "build/teacher"
OUT = BIN / "results"
OUT.mkdir(exist_ok=True, parents=True)


def resources(estimate_mib):
    class Memory(ctypes.Structure):
        _fields_ = [("length",ctypes.c_uint32),("load",ctypes.c_uint32),
                    ("total",ctypes.c_uint64),("free",ctypes.c_uint64),("tail",ctypes.c_uint64*5)]
    m=Memory()
    m.length=ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        raise OSError("memory status")
    free=shutil.disk_usage(DB).free
    print("available MiB",m.free>>20,"disk GiB",round(free/2**30,2),flush=True)
    if free < 50*2**30 + (64<<20) or m.free < ((estimate_mib+512)<<20):
        raise SystemExit("insufficient margin for bounded run")
    return dict(available_ram=m.free,free_disk=free,estimated_peak_mib=estimate_mib)


def run(label,cmd,estimate=128,lines=False):
    mem=resources(estimate)
    print("running",label,flush=True)
    raw=subprocess.check_output(cmd)
    report = [json.loads(l) for l in raw.splitlines()] if lines else json.loads(raw)
    result=dict(revision=REV,finished=egwy.timestamp(),resources=mem,report=report)
    save(OUT/(label+".json"), result)
    if lines:
        for x in report:
            if "rates" in x:
                print(x.get("task","windows"),x.get("batch",x.get("id")),round(statistics.median(x["rates"])),flush=True)
    else:
        print({k:v for k,v in report.items() if k not in ("rows","raw_histogram")},flush=True)
    return report


def read(name):
    data=json.loads((OUT/(name+".json")).read_bytes())
    if data["revision"]!=REV:
        raise ValueError("revision")
    return data["report"]


def solve():
    solution=BIN / "three.bin"
    value=run("retro",[BIN/"retro.exe",solution])
    if (value["raw"],value["turns"],value["representatives"])!=(2691920,147661920,169626):
        raise ValueError("wrong independent domain")
    print("3v3 solution SHA256",hashlib.sha256(solution.read_bytes()).hexdigest())


def compare():
    result=run("three",[BIN/"compare_three.exe",DB,BIN/"three.bin"])
    if result["roots"]!=169626 or any(v for k,v in result.items() if k.endswith("_errors")):
        raise ValueError("3v3 mismatch")


def verify_witnesses():
    sys.path.insert(0,str(ROOT/"tests"))
    sys.path.insert(0,str(ROOT/"tablebase"))
    from reference import Game
    from egwy7 import Reader
    raw=(OUT/"diff.bin.witness.bin").read_bytes()
    games=plies=0
    g=Game(limits=(50,3))
    keys=set()
    for word, in struct.iter_unpack("<H",raw):
        p=g.state
        if p.total(p.player)>=3:
            keys.add(p.key())
        if word==65535:
            if not g.status() and len(g.previous)!=512:
                raise ValueError("incomplete witness")
            games+=1
            g=Game(limits=(50,3))
        else:
            legal=p.turns()
            if g.status(legal):
                raise ValueError("turn after terminal")
            g=g.next(next(m for m in legal if m.code()==word))
            plies+=1
    families=set()
    with Reader(mib=8) as reader:
        rows=reader.batch(list(keys))
        for v in rows:
            if v.error:
                raise ValueError("unavailable witness")
            families.add((v.sector<<32)|v.slot)
    roots=array.array("Q")
    roots.frombytes((OUT/"diff.bin").read_bytes())
    report=read("diff")
    if games!=report["games"] or len(families)!=report["witnessed"] or not families.issubset(roots):
        raise ValueError("mismatch replaying witnessed families")
    result=dict(sha256=hashlib.sha256(raw).hexdigest(),games=games,plies=plies,
                literal=len(keys),families=len(families))
    print(result,flush=True)
    save(OUT/"witnesses.json",result)


def audit(mode):
    cmd=[BIN/"teacher_audit.exe",DB,mode]
    if mode!="scan":
        cmd.extend(["550" if mode=="diff" else "300","-1",OUT/(mode+".bin")])
    if mode=="bellman":
        scan=read("scan")
        maxima=OUT/"maxima.txt"
        maxima.write_text("".join(f"{i} {scan['rows'][str(i)][5]}\n" for i in
                                  sorted(map(int,scan["rows"]))),encoding="ascii")
        cmd.append(maxima)
    result=run(mode,cmd,192)
    if result["sectors"]!=546 or (mode=="diff" and result["n"]<200000):
        raise ValueError("insufficient coverage")
    if mode=="diff":
        verify_witnesses()
    if mode=="bellman":
        a,b=array.array("Q"),array.array("Q")
        a.frombytes((OUT/"diff.bin").read_bytes())
        b.frombytes((OUT/"bellman.bin").read_bytes())
        if len(a)!=read("diff")["n"] or len(b)!=result["n"]:
            raise ValueError("family set size")
        overlap=0
        extra=0
        for key in b:
            j=bisect.bisect_left(a,key)
            if j<len(a) and a[j]==key:
                overlap+=1
            elif (key>>32)!=33:
                extra+=1
        print("overlap",overlap,"additional non-33",extra)
        save(OUT/"families.json",dict(shared=overlap,additional_non33=extra))
        if extra<100000:
            raise ValueError("insufficient additional Bellman roots")


def coverage():
    scan,ref,backs=map(read,("scan","diff","bellman"))
    rows={}
    def name_id(name):
        fields=Path(name).stem.split("_")[1:]
        return int("".join(fields))
    for name in sorted(egwy.sectors()):
        key=str(name_id(name))
        meta=json.loads((DB/"manifest"/(name+".json")).read_bytes())
        physical=scan["rows"][key]
        d=ref["rows"][key]
        b=backs["rows"][key]
        if (physical[0]!=meta["slots"] or sum(physical[1:4])!=physical[0] or
            not d[0] or not b[0] or sum(d[1:4])!=d[0] or sum(b[1:4])!=b[0]):
            raise ValueError(name)
        rows[name]=dict(**meta,physical_WDL=physical[1:4],max_raw=physical[4],max_slot=physical[5],
                        differential_WDL=d[1:4],replay=d[4],bellman_WDL=b[1:4],
                        exhaustive=key=="33")
    if read("three")["roots"]!=169626:
        raise ValueError("missing exhaustive result")
    save(OUT/"coverage.json",dict(revision=REV,reader=egwy.CODE,files=rows,
                                  families=json.loads((OUT/"families.json").read_bytes())))
    print("sector receipts",len(rows),"physical slots",sum(r["slots"] for r in rows.values()))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("task",choices=["solve","compare","diff","scan","bellman","coverage","verify","benchmark","sample","windows","chain"])
    parser.add_argument("--mib",nargs="+",type=int,choices=[8,32,64,128,256],default=[32,8,64,128,256])
    args=parser.parse_args()
    task=args.task
    if task in ("solve","verify"):
        solve()
    if task in ("compare","verify"):
        compare()
    for mode in ("scan","diff","bellman"):
        if task in (mode,"verify"):
            audit(mode)
    if task in ("coverage","verify"):
        coverage()
    if task in ("chain","verify"):
        run("chain",[sys.executable,"-B",ROOT/"tests/long_distance.py"],96)
    if task=="benchmark":
        for budget in args.mib:
            run(f"bench-{budget}",[BIN/"teacher_bench.exe",DB,str(budget)],budget+64,True)
        run("bridge",[sys.executable,"-B",ROOT/"benchmarks/bridge.py"],96,True)
    if task=="sample":
        run("sampling",[sys.executable,"-B",ROOT/"benchmarks/sampling.py"],128,True)
    if task=="windows":
        run("windows",[BIN/"window_bench.exe",DB],96,True)


if __name__=="__main__":
    main()
