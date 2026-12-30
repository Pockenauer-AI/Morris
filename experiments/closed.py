"""Generate, validate and measure teacher-free 3/4-stone endgame artifacts."""
from common import OUT,ROOT,Watch,save
from pairs import digest
import argparse
import json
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
    watch=Watch(660,128<<20,1350)
    directory=OUT/("closed-"+str(level))
    directory.mkdir(exist_ok=True)
    args=[str(directory),str(level)]
    record=dict(level=level,solverSource=digest(ROOT/"agents/endings.cpp"))
    report=native("endings",args,160,watch)
    record["solver"]=report
    sectors=["33","34","43","44"][:[0,1,3,4][level]]
    for s,row in zip(sectors,report["report"][:-1],strict=True):
        assert row["sector"]==s and row["classes"]==row["win"]+row["draw"]+row["loss"]
        assert row["physical"]=={"33":2691920,"34":12113640,"43":12113640,"44":10626*4845}[s]
        for kind in ("rank","pick","reduced","outcome"):
            path=directory/(s+"."+kind)
            assert path.stat().st_size==row["classes"]
        if s=="33":
            assert (row["win"],row["draw"],row["loss"],row["turns"])==(140621,269,28736,9304570)
            assert (directory/"33.rank").read_bytes()==(ROOT/"build/teacher/values.packed").read_bytes()
    if solver_only:
        save(directory/"pilot.json",record)
        return
    record["verifierSource"]=digest(ROOT/"tests/verify_endings.cpp")
    record["checker"]=native("verify_endings",args,250,watch)
    record["negative"]={}
    for s,kind in [("33","rank"),("33","pick"),("33","reduced"),("33","outcome"),(sectors[-1],"pick")]:
        path=directory/(s+"."+kind)
        data=path.read_bytes()
        try:
            path.write_bytes(bytes([data[0]^1])+data[1:])
            record["negative"][path.name]=native("verify_endings",args,100,watch,True)
        finally:
            path.write_bytes(data)
        watch.check()
    path=directory/"33.rank"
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
    p.add_argument("level",type=int,choices=[1,2,3])
    p.add_argument("--solver-only",action="store_true")
    a=p.parse_args()
    run(a.level,a.solver_only)
