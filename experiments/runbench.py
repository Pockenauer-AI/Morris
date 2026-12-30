"""Run a bounded benchmark on the external arrays. Node never opens either teacher."""
from common import OUT,ROOT,resource_check
import argparse
import subprocess
import sys
import time
import psutil


def bounded(command,seconds=400,ram=700):
    resource_check(256<<20,ram)
    start=time.monotonic()
    proc=subprocess.Popen(command,cwd=ROOT)
    try:
        while proc.poll() is None:
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                resource_check(1<<20,400)
                if time.monotonic()-start>seconds:
                    raise TimeoutError("Benchmark time limit")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    if proc.returncode:
        raise SystemExit(proc.returncode)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("plan")
    p.add_argument("--file",choices=["dev","final","pilot","related","flying","policy","practice"],default="dev")
    p.add_argument("--limit",type=int,default=0)
    p.add_argument("--seconds",type=int,default=400)
    a=p.parse_args()
    bounded(["node","experiments/bench.mjs",str(OUT),a.file,a.plan,str(a.limit)],a.seconds)
