"""Measure serial Python dispatch, preallocated ABI and Python conversion separately."""
import ctypes as c
import json
from pathlib import Path
import sys
import time
import statistics
import math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tablebase"))
from egwy7 import Reader, U64, Result


def measure(label,n,call):
    repeats=max(3,8192//max(n,1))
    rates,latencies=[],[]
    for _ in range(5):
        start=time.perf_counter_ns()
        for i in range(repeats):
            t=time.perf_counter_ns()
            call()
            latencies.append(time.perf_counter_ns()-t)
        rates.append(max(1,n)*repeats*1e9/(time.perf_counter_ns()-start))
    latencies.sort()
    print(json.dumps(dict(task=label,batch=n,rates=rates,calls=repeats,
                          p50_us=statistics.median(latencies)/1000,
                          p95_us=latencies[math.ceil(.95*len(latencies))-1]/1000)))


with Reader() as db:
    keys=[int(db.raw(33,i*23)["key"],16) for i in range(8192)]
    for n in (0,1,32,256,1024,8192):
        data=keys[:n]
        source=(U64*n)(*data)
        target=(Result*n)()
        def direct():
            if db.call_batch(db.handle,source,target,n,0):
                raise RuntimeError("batch")
        direct()
        if any(v.error for v in target):
            raise RuntimeError("missing benchmark value")
        measure("abi",n,direct)
        if n:
            measure("python",n,lambda: db.batch(data,"input"))
