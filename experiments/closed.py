"""Generate, validate and measure independent three to five stone endgames."""
from common import OUT,ROOT,Watch,save
from pairs import digest
import argparse
import json
import math
import subprocess
import psutil
import time

EXES=ROOT/"build/Release"


def native(name,args,seconds,watch,fail=False):
    started=time.perf_counter()
    task=subprocess.Popen([EXES/(name+".exe"),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    stats=psutil.Process(task.pid)
    ram=0
    cpu=0
    try:
        while task.poll() is None:
            try:
                cpu=sum(stats.cpu_times()[:2])
                mem=stats.memory_info()
                ram=max(ram,getattr(mem,"peak_wset",mem.rss))
            except psutil.NoSuchProcess:
                pass
            try:
                task.wait(timeout=.12)
            except subprocess.TimeoutExpired:
                watch.check()
                if time.perf_counter()-started>seconds:
                    raise TimeoutError("Native time cap")
    finally:
        if task.poll() is None:
            task.kill()
            task.wait()
    out,err=task.communicate()
    if fail:
        if task.returncode!=1 or "rejected:" not in err:
            raise RuntimeError("Invalid byte sequence accepted")
        return err.strip()
    if task.returncode:
        raise RuntimeError(err)
    print(out,flush=True)
    return dict(tool=name,report=[json.loads(line) for line in out.splitlines()],peakBytes=ram,
                observedCpu=cpu,elapsed=time.perf_counter()-started)


def run(level,solver_only):
    large=level>=5
    watch=Watch(2130 if large else 710,(440 if large else 150)<<20,2050 if large else 1350)
    directory=OUT/("closed-"+str(level))
    directory.mkdir(exist_ok=True)
    args=[str(directory),str(level)]
    record=dict(level=level,solverSource=digest(ROOT/"agents/endings.cpp"))
    report=native("endings",args,380 if large else 160,watch)
    record["solver"]=report
    sectors=["33","34","43","44","35","53","45","54","55"][:[0,1,3,4,6,8,9][level]]
    for s,row in zip(sectors,report["report"][:-1],strict=True):
        assert row["sector"]==s and row["classes"]==row["win"]+row["draw"]+row["loss"]
        a,b=map(int,s)
        assert row["physical"]==math.comb(24,a)*math.comb(24-a,b)
        for kind in ("rank","pick","reduced","outcome"):
            path=directory/(s+"."+kind)
            assert path.stat().st_size==row["classes"]
            if level>=4 and max(a,b)<=4:
                # All earlier streams must remain byte-identical to the independent audit.
                prior=json.loads((ROOT/"docs/research/campaign/endings.json").read_text())
                assert digest(path)==prior["closed-3"]["files"][s][kind]["sha256"]
        if s=="33":
            assert (row["win"],row["draw"],row["loss"],row["turns"])==(140621,269,28736,9304570)
            assert (directory/"33.rank").read_bytes()==(ROOT/"build/teacher/values.packed").read_bytes()
    if solver_only:
        save(directory/"pilot.json",record)
        return
    record["verifierSource"]=digest(ROOT/"tests/verify_endings.cpp")
    record["checker"]=native("verify_endings",args,1100 if large else 320,watch)
    checked={x["sector"]:x for x in record["checker"]["report"][:-1]}
    assert set(checked)==set(sectors)
    for row in report["report"][:-1]:
        r=checked[row["sector"]]
        assert r["literal"]==2*row["physical"] and r["terminal"]==row["blocked"]
        assert r["turns"]==row["turns"] and r["classes"]==row["classes"]
        assert r["checks"]==32*r["classes"]
    record["negative"]={}
    tests=[("33","rank"),("33","pick"),("33","reduced"),("33","outcome"),(sectors[-1],"pick")]
    if large:
        tests=[(sectors[-1],kind) for kind in ("rank","pick","reduced","outcome")]
    for s,kind in tests:
        path=directory/(s+"."+kind)
        data=path.read_bytes()
        try:
            path.write_bytes(bytes([data[0]^1])+data[1:])
            record["negative"][path.name]=native("verify_endings",args,100,watch,True)
        finally:
            path.write_bytes(data)
        watch.check()
    path=directory/((sectors[-1] if large else "33")+".rank")
    data=path.read_bytes()
    try:
        path.write_bytes(data[:-1])
        record["negative"]["truncated"]=native("verify_endings",args,100,watch,True)
    finally:
        path.write_bytes(data)
    summary=subprocess.run(["node","experiments/endbytes.mjs",str(directory),*sectors],
                           capture_output=True,check=True,timeout=140,text=True)
    record["files"]=json.loads(summary.stdout)
    record["run"]=watch.record()
    save(OUT/("closed-"+str(level)+".json"),record)
    print(record["checker"]["peakBytes"],record["run"]["elapsed"],record["negative"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("level",type=int,choices=range(1,7))
    p.add_argument("--solver-only",action="store_true")
    a=p.parse_args()
    run(a.level,a.solver_only)
