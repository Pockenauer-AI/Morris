"""Verify before listing. Only install .sec2 and the adjusted Standard key."""
import argparse
import ctypes
import hashlib
import math
from pathlib import Path, PureWindowsPath
import re
import subprocess
import time
import zlib

from count_positions import orbits
from malom_acquire import (ART,B,DB,DL,NAME,PAYLOAD,KEY,external,require,resources,save,verify)

ARCHIVE = external(DL/NAME/next(iter(PAYLOAD)))
EXE = B/"x64/7za.exe"
EXE_SHA = "b23235958aa072e60e5d380c0f5bd695541dd9f22b822f7b4d33d4b290ba19cd"


def expected():
    key=(B/"std.secval").read_bytes()
    require(hashlib.sha256(key).hexdigest()==KEY,"adjusted key")
    orbit=orbits()
    result={"std.secval":len(key)}
    for row in key.decode().splitlines()[3:]:
        a,b,h,j,s=map(int,row.split())
        result[f"std_{a}_{b}_{h}_{j}.sec2"]=68+3*orbit[a,0]*math.comb(24-a,b)
    return result


def parse_listing(text):
    records=[]
    seen=set()
    for block in text.strip().split("\n\n"):
        item=dict(line.split(" = ",1) for line in block.splitlines() if " = " in line)
        name=item["Path"]
        path=PureWindowsPath(name)
        require(not path.anchor and 1<=len(path.parts)<=2 and str(path)==name and
                all(re.fullmatch(r"[\w .()+-]+",part) and not part.endswith((".", " "))
                    and not PureWindowsPath(part).is_reserved() for part in path.parts),"unsafe path "+name)
        require(name.lower() not in seen and item.get("Encrypted","-")=="-" and
                not any(k in item for k in ("Symbolic Link","Hard Link","Alternate Stream")) and
                not any(x in item.get("Attributes","") for x in ("L","l")),"unsafe member "+name)
        seen.add(name.lower())
        item["Size"]=int(item["Size"])
        require(0<=item["Size"]<2**31,"size")
        records.append(item)
    return records


def inspect():
    require(hashlib.sha256(EXE.read_bytes()).hexdigest()==EXE_SHA,"7za version")
    resources()
    verify()
    raw=subprocess.check_output([EXE,"l","-ba","-slt","-sccUTF-8",ARCHIVE])
    entries=parse_listing(raw.decode("utf8").replace("\r",""))
    save(ART/"archive.json",entries)
    exp=expected()
    data={}
    for e in entries:
        name=PureWindowsPath(e["Path"]).name
        if name not in exp:
            print("excluded",e["Path"],e["Size"])
            continue
        extra=e["Size"]-exp[name]
        require(name not in data and 0<=extra<=8*65536 and extra%8==0 and
                re.fullmatch("[0-9A-F]{8}",e["CRC"]),"size or CRC "+name)
        data[name]=e
    print(len(entries),sum(e["Size"] for e in entries),len(data),sum(e["Size"] for e in data.values()))
    print("sample",entries[:2],"methods",set(e.get("Method") for e in entries))
    require(data.keys()==exp.keys(),str(exp.keys()-data.keys())[:200])
    return data


def allocated(path):
    size=ctypes.windll.kernel32.GetCompressedFileSizeW(str(path),None)
    require(size!=-1,"allocation")
    return size & 0xffffffff


def check(path,item):
    require(external(path)==path and path.is_file() and path.stat().st_size==item["Size"],str(path))
    h=hashlib.sha256()
    crc=0
    with path.open("rb") as f:
        while block:=f.read(4<<20):
            h.update(block)
            crc=zlib.crc32(block,crc)
    require(f"{crc:08X}"==item["CRC"],"CRC "+str(path))
    if path.name=="std.secval":
        require(h.hexdigest()==KEY,"wrong bundled key")
    return dict(bytes=item["Size"],allocated=allocated(path),sha256=h.hexdigest(),crc=item["CRC"])


def complete_prefix(path,item):
    resources(4<<30,768)
    with subprocess.Popen([EXE,"e","-so","-mmt=1",ARCHIVE,item["Path"]],stdout=subprocess.PIPE) as p:
        try:
            with path.open("r+b") as f:
                remaining=path.stat().st_size
                while chunk:=p.stdout.read(1<<20):
                    resources(2<<30,256)
                    size=min(remaining,len(chunk))
                    if size:
                        require(f.read(size)==chunk[:size],"partial prefix mismatch")
                        remaining-=size
                    if size<len(chunk):
                        f.write(chunk[size:])
            require(p.wait()==0,"partial decode")
        finally:
            if p.poll() is None:
                p.terminate()
    check(path,item)


def install(data):
    resources(3<<30,768)
    DB.mkdir(parents=True,exist_ok=True)
    require(external(DB)==DB and all(p.name in data and not p.is_symlink() for p in DB.iterdir()),"unexpected destination")
    require(not (DB.stat().st_file_attributes & 0x800),"use plain destination, run normalize for earlier compressed extraction")
    remaining=[]
    for name,e in data.items():
        path=DB/name
        if path.exists():
            if path.stat().st_size != e["Size"]:
                # Permit continuation only for this installer's interrupted
                # output. Re-decode and verify the existing prefix in place.
                require(path.stat().st_size < e["Size"] and any(ART.glob("extraction*.json")), "unexpected existing file")
                complete_prefix(path,e)
            check(path,e)
        else:
            remaining.append(e["Path"])
    if remaining:
        require(resources()["free"] >= (53<<30)+sum(e["Size"] for e in data.values() if e["Path"] in remaining),
                "insufficient space, run normalize first")
        names=B/"allowlist.txt"
        names.write_text("\n".join(remaining)+"\n",encoding="utf-8")
        proc=subprocess.Popen([EXE,"e","-mmt=1","-aos","-bd","-bso0","-scsUTF-8",
                               "-o"+str(DB),ARCHIVE,"@"+str(names)],cwd=B)
        log=[]
        try:
            while proc.poll() is None:
                r=resources(2<<30,256)
                if not log or time.monotonic()-last>=15:
                    last=time.monotonic()
                    r["files"]=len(list(DB.iterdir()))
                    log.append(r)
                    print(r,flush=True)
                    save(ART/"extraction-plain.json",log)
                time.sleep(.5)
            require(proc.returncode==0,"7z extraction failed")
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
    verify_install(data)


def normalize(data):
    """Undo inherited compression. Recompress closed files only as needed."""
    DB.mkdir(parents=True,exist_ok=True)
    require(external(DB)==DB and all(p.name in data and p.is_file() and not p.is_symlink()
                for p in DB.iterdir()),"unexpected destination")
    def compact(path,mode):
        subprocess.run(["compact.exe",mode,"/Q",path],check=True,stdout=subprocess.DEVNULL)
    log=[]
    if DB.stat().st_file_attributes & 0x800:
        compact(DB,"/U")
    require(not (DB.stat().st_file_attributes & 0x800),"plain folder")
    plain=[]
    need=56<<30
    for name,e in data.items():
        p=DB/name
        if not p.exists() or p.stat().st_size==0:
            need+=e["Size"]
            if p.exists() and p.stat().st_file_attributes & 0x800:
                compact(p,"/U")
        elif p.stat().st_file_attributes & 0x800:
            plain.append(p)
    def record(label):
        log.append(dict(step=label,**resources(ram=256)))
        save(ART/"allocation-xpress.json",log)
        if len(log)%20==1:
            print(log[-1],flush=True)
    record("start")
    # Largest compressed allocations return the most working space on
    # machines showing double reservations. Keep the 50 GiB floor regardless.
    for p in sorted(plain,key=allocated,reverse=True):
        resources(data[p.name]["Size"]+(512<<20),384)
        compact(p,"/U")
        record("plain "+p.name)
    if resources()["free"]<need:
        # Compact closed plain files individually, measuring actual gains.
        for p in sorted(DB.glob("*.sec2"),key=lambda x:-x.stat().st_size):
            if resources(ram=384)["free"]>=need+(6<<30):
                break
            if p.stat().st_file_attributes & 0x800 or p.stat().st_size<16<<20 or allocated(p)<p.stat().st_size:
                continue
            resources(data[p.name]["Size"]+(512<<20),384)
            subprocess.run(["compact.exe","/C","/Q","/EXE:XPRESS16K",p],check=True,stdout=subprocess.DEVNULL)
            check(p,data[p.name])
            record("XPRESS16K "+p.name)
    print("required free",need,"current",resources(),flush=True)
    require(resources()["free"]>=need,"insufficient free disk")


def verify_install(data):
    files={}
    require({p.name for p in DB.iterdir()}==data.keys(),"installation inventory")
    for name,item in data.items():
        resources(ram=256)
        files[name]=check(DB/name,item)
    save(ART/"installed.json",files)
    print("verified",len(files),sum(x["bytes"] for x in files.values()),
          sum(x["allocated"] for x in files.values()),resources(ram=256))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("task",choices=["inspect","install","validate","normalize"])
    args=parser.parse_args()
    inventory=inspect()
    if args.task=="normalize":
        normalize(inventory)
    if args.task=="install":
        install(inventory)
    if args.task=="validate":
        verify_install(inventory)
