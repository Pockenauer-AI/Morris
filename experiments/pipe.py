"""Verify the shipped player against a bounded M1 stream. No game data is written."""
from common import OUT,ROOT,Watch,save
from pairs import digest
import argparse
import json
import psutil
import subprocess
import time


def test(level):
    pilot=level==1
    watch=Watch(210 if pilot else 1700,2<<20,1150 if pilot else 1520)
    directory=OUT/"closed-6"
    records=json.loads((ROOT/"docs/research/campaign/native-five.json").read_text())["closed-6"]
    for s,files in records["files"].items():
        if not pilot or s=="33":
            for fmt,meta in files.items():
                assert digest(directory/(s+"."+fmt))==meta["sha256"]
    native=ROOT/"build/Release/verify_endings.exe"
    proof=subprocess.Popen([native,directory,str(level),"--stream"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    active=[proof]
    peak=[0,0]
    cpu=[0.,0.]
    try:
        verify=subprocess.Popen(["node","--max-old-space-size=240","tests/emitted.mjs",str(level)],
                                stdin=proof.stdout,stdout=subprocess.PIPE)
        proof.stdout.close()
        active.append(verify)
        procs=[psutil.Process(p.pid) for p in active]
        while any(p.poll() is None for p in active):
            watch.check()
            for i,p in enumerate(procs):
                try:
                    current=p.memory_info()
                    peak[i]=max(peak[i],getattr(current,"peak_wset",current.rss))
                    cpu[i]=max(cpu[i],sum(p.cpu_times()[:2]))
                except psutil.NoSuchProcess:
                    pass
            if any(p.returncode for p in active):
                break
            time.sleep(.25)
    finally:
        for p in active:
            if p.poll() is None:
                p.kill()
            p.wait()
    summary=proof.stderr.read().decode()
    if any(p.returncode for p in active):
        raise RuntimeError((summary[-250:],[p.returncode for p in active]))
    checked=[json.loads(line) for line in summary.splitlines()]
    expected=[s for s in records["checker"]["report"] if "sector" in s and (not pilot or s["sector"]=="33")]
    assert checked[:-1]==expected
    result=json.loads(verify.stdout.read())
    assert result["edges"]==sum(s["turns"] for s in expected)
    assert result["roots"]==sum(s["classes"] for s in expected)
    result.update(secondsNative=checked[-1]["seconds"],sampledCpu=cpu,peakBytes=peak,
                  code={name:digest(ROOT/name) for name in ("tests/emitted.mjs","tests/verify_endings.cpp",
                        "experiments/pipe.py")},executable=digest(native),run=watch.record())
    save(OUT/("emitted-"+str(level)+".json"),result)
    print(result)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("level",type=int,choices=(1,6))
    test(p.parse_args().level)
