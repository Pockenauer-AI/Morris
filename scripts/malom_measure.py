"""M2B local measurements and exhaustive release-specific framing checks."""
import argparse
from collections import Counter
import json
from statistics import median
import subprocess
import time

from count_positions import orbits
from m2b import B,DB,ART,emit,malom,resources,require,save


def scan():
    resources(ram=640)
    sectors={}
    totals=Counter()
    hist=Counter()
    orbit=orbits()
    t=time.monotonic()
    with subprocess.Popen([B/"scan.exe",DB],stdout=subprocess.PIPE) as proc:
        for line in proc.stdout:
            r=json.loads(line)
            s=r["id"]
            require(s not in sectors and orbit[s//1000,s//100%10]==r["physical"]-r["redirects"],str(s))
            sectors[s]=r
            hist.update(r["draws"])
            for name in ("wins","losses","physical","redirects","counts","negative_d"):
                totals[name]+=r[name]
            if len(sectors)%50==0:
                print(len(sectors),round(time.monotonic()-t),resources(ram=256),flush=True)
                save(B/"scan-progress.json",sectors)
        require(proc.wait()==0 and len(sectors)==498,"scan")
    require(totals["physical"]==27860688626 and totals["physical"]-totals["redirects"]==26761334939,"physical")
    emit("scan",dict(**totals,classes=len(hist),draws=sum(hist.values()),histogram=hist,sector=sectors,
                     max_dtm=max(r["max_dtm"] for r in sectors.values()),seconds=time.monotonic()-t))


def disk():
    # Windows synchronous 4 MiB reads, one request outstanding, no OS file
    # buffering. The controller and device may still cache reads.
    import ctypes as c
    k=c.WinDLL("kernel32",use_last_error=True)
    pointer=c.c_void_p
    k.CreateFileW.restype=pointer
    k.CreateFileW.argtypes=[c.c_wchar_p,c.c_uint,c.c_uint,pointer,c.c_uint,c.c_uint,pointer]
    k.ReadFile.argtypes=[pointer,pointer,c.c_uint,c.POINTER(c.c_uint),pointer]
    k.CloseHandle.argtypes=[pointer]
    size=4<<20
    buf=c.create_string_buffer(size+65536)
    aligned=(c.addressof(buf)+65535)&~65535
    path=DB/"std_9_9_0_0.sec2"
    rates=[]
    for rep in range(3):
        handle=k.CreateFileW(str(path),0x80000000,1,None,3,0x20000000,None)
        if handle==pointer(-1).value:
            raise c.WinError(c.get_last_error())
        try:
            done=c.c_uint()
            t=time.perf_counter()
            for i in range(256):
                if not k.ReadFile(handle,aligned,size,done,None) or done.value!=size:
                    raise c.WinError(c.get_last_error())
            rates.append(1024/(time.perf_counter()-t))
        finally:
            k.CloseHandle(handle)
    return rates


def benchmark():
    runs={}
    for mib in [32,1,8,64]:
        print("budget",mib,resources(ram=640),flush=True)
        rows=[]
        with subprocess.Popen([B/"bench.exe",DB,str(mib)],stdout=subprocess.PIPE) as p:
            for line in p.stdout:
                row=json.loads(line)
                rows.append(row)
                if "rates" in row:
                    print(row["task"],row["batch"],round(median(row["rates"])),flush=True)
            require(p.wait()==0,"benchmark")
        runs[mib]=rows
        save(B/"bench-progress.json",runs)
    bridge={}
    with malom.Reader(mib=32) as db:
        keys=[db.inverse(3300,i*23) for i in range(8192)]
        require(all(not r.error for r in db.batch(keys)),"warm")
        for size in (0,1,32,256,1024,8192):
            rates=[]
            for rep in range(5):
                t=time.perf_counter()
                if not size:
                    for k in keys:
                        db.query(k)
                else:
                    for i in range(0,len(keys),size):
                        db.batch(keys[i:i+size],"input")
                rates.append(len(keys)/(time.perf_counter()-t))
            bridge[size]=rates
        print("Python hot", {k:round(median(v)) for k,v in bridge.items()})
    emit("benchmarks",dict(native=runs,python_hot=bridge,seed=226201,unbuffered_MiB_s=disk()))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("task",choices=["scan","benchmark"])
    if parser.parse_args().task=="scan":
        scan()
    else:
        benchmark()
