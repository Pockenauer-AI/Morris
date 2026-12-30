"""Copy only compact aggregate results, local digests and inventory metadata."""
import json
from m2b import ART,B,EVIDENCE,KEY,REV,INFO,ROOT,DB,M2A,digest,require,resources,save
from malom_acquire import PINS,PAYLOAD,NAME
from malom_install import EXE_SHA,allocated

def read(p):
    return json.loads(p.read_bytes())


def export():
    sessions=[]
    for p in sorted(ART.glob("session-*.json")):
        rows=read(p)
        session=dict(start=rows[0]["time"],last_sample=rows[-1]["time"],
                     min_free=min(r["free"] for r in rows),min_ram=min(r["available"] for r in rows),
                     seed_max=max(r["seeds"] for r in rows),peer_max=max(r["peers"] for r in rows))
        session.update({k:rows[-1][k] for k in ("pieces","state","down","up","done","payload_down","payload_up")})
        sessions.append(session)
    files=read(ART/"installed.json")
    require(len(files)==499 and files["std.secval"]["sha256"]==KEY,"inventory")
    for n,item in files.items():
        require(item["bytes"]==(DB/n).stat().st_size,"size")
        item["allocated"]=allocated(DB/n)
    inventory=read(ART/"archive.json")
    save(EVIDENCE/"installation.json",files)
    save(EVIDENCE/"archive.json",inventory)
    operations={}
    for p in list(ART.glob("allocation*.json"))+list(ART.glob("extraction*.json")):
        log=read(p)
        operations[p.name]=dict(first=log[0],last=log[-1],min_ram=min(r["available"] for r in log),
                                min_free=min(r["free"] for r in log))
    save(EVIDENCE/"provenance.json",dict(pin=PINS,info_hash=INFO,source=REV,key_sha256=KEY,
        torrent=NAME,expected_sizes=PAYLOAD,hashes=read(ART/"verified.json"),
        pieces=5942,piece_bytes=2097152,transfer_samples=sessions,operations=operations,
        observation="Per-torrent snapshots, stopped sessions may exclude an unsampled tail. Local digests are not signatures.",
        archive_members=len(inventory),archive_logical=sum(x["Size"] for x in inventory),
        installed_logical=sum(x["bytes"] for x in files.values()),
        installed_allocated=sum(x["allocated"] for x in files.values()),sectors=498,
        tools={"7za.exe":EXE_SHA,"extra.7z":digest(B/"extra.7z"),"client_lock":digest(ROOT/"configs/malom-client.txt")},
        binaries={p.name:digest(p) for p in B.iterdir() if p.suffix in (".dll",".exe")},
        independent=digest(M2A/"three.bin"),witness=digest(M2A/"results/diff.bin.witness.bin"),
        current=resources()))
    for name in ("samples","source_tests","synthetic","synthetic_diff","physical_three","three","fixtures","differential",
                 "analysis","cases","scan","benchmarks_8handles","benchmarks"):
        r=read(B/(name+".json"))
        require(r["source"]==REV and r["info"]==INFO and r["key_sha256"]==KEY,name)
        save(EVIDENCE/(name+".json"),r)


if __name__=="__main__":
    export()
