"""Independent data audit and clean retraining of the one approved release candidate."""
import learn
from learn import OUT,Watch,SPLIT,REV,save,load,fit,np,ROOT
from verify_opening import reduced,orbit
from tablebase.egwy7 import Reader
from pairs import digest
from common import external
from pathlib import Path
import base64
import hashlib
import json
import subprocess
import tempfile
import time


def audit(rows,watch):
    start=time.monotonic()
    sealed=0
    families=set()
    counts=[0,0,0]
    with Reader(mib=96) as db:
        for i in range(0,len(rows),8192):
            watch.check()
            queries=[]
            expected=[]
            for row in rows[i:i+8192]:
                k=int(row['key'])
                mover,opponent=divmod(reduced(k),2**24)
                h,g=(k>>48)%16,(k>>52)%16
                if k>>56:
                    h,g=g,h
                family=mover+opponent*2**24+h*2**48+g*2**52
                assert family==int(row['family']) and family not in families
                families.add(family)
                code=hashlib.sha256(SPLIT.encode('ascii')+family.to_bytes(8,'little')).digest()
                bucket=int.from_bytes(code[:8],"big")%10000
                split=(bucket>=8000)+(bucket>=9000)
                assert split==int(row['split'])
                counts[split]+=1
                if split==2:
                    assert int(row['wdl'])==-2
                    sealed+=1
                else:
                    queries.append(k)
                    expected.append((int(row['wdl']),int(row['dtm'])))
            for value,truth in zip(db.batch(queries,"block"),expected,strict=True):
                if value.error or (value.wdl,value.dtm)!=truth:
                    raise ValueError("Label mismatch")
            if i%(8192*16)==0:
                print(i,counts,flush=True)
    assert counts==[642620,27562,27460]
    orbit.cache_clear()
    return dict(counts=counts,families=len(families),verified=len(rows)-sealed,seconds=time.monotonic()-start)


def reproduce():
    w=Watch(980,230<<20,1500)
    expected=json.loads((OUT/"distribution.json").read_text())
    target=next(m for m in expected["models"] if m["name"]=="g12")
    release=json.loads((ROOT/"configs/release-model.json").read_text())
    assert release["source"]=="egwy7@"+REV and release["split"]==SPLIT
    assert target["sha256"]["8"]==release["sha256"]
    tmp=Path(tempfile.mkdtemp(prefix="audit-g12-",dir=OUT))
    external(tmp)
    data=np.concatenate([load(),load("active"),load("practice")])
    audit_log=audit(data,w)
    data=data[data["split"]!=2]
    assert hashlib.sha256(data.tobytes()).hexdigest()==expected["input_digest"]
    data["key"].astype("<u8").tofile(tmp/"extended-keys.u64")
    subprocess.run(["node","training/extract.mjs",str(tmp),"extended"],cwd=ROOT,timeout=100,check=True)
    x=np.memmap(tmp/"extended-x.f32",mode="r",dtype="<f4").reshape(-1,64)
    assert len(x)==len(data) and hashlib.sha256(x).hexdigest()==expected["features"]
    stage=[]
    for split in (0,1):
        ids=np.flatnonzero(data["split"]==split)
        np.random.default_rng(2027).shuffle(ids)
        rows=data[ids]
        stage.append((x[ids][:,:44],(rows["wdl"].astype(np.int32)+1,rows["dtm"].astype(np.float32))))
    del x,data,rows
    learn.OUT=tmp
    actual=fit("g12",[44,12,3],stage[0],stage[1],18,3001,w)
    prefix="export const weights='"
    payload=(ROOT/"website/parameters.mjs").read_text("ascii")
    assert payload.startswith(prefix) and payload.endswith("';\n")
    model=base64.b64decode(payload[len(prefix):-3],validate=True)
    assert len(model)==release["bytes"] and (tmp/"g12-8.bin").read_bytes()==model
    assert actual["sha256"]==target["sha256"] and actual["best"]==target["best"]
    assert actual["curve"]==target["curve"]
    result=dict(audit=audit_log,input=expected["input_digest"],features=expected["features"],
                judge=REV,split=SPLIT,seed=3001,best=actual["best"],fitSeconds=actual["seconds"],
                curveMatched=True,sha256=actual["sha256"],numpy=np.__version__,run=w.record(),
                sources={f:digest(ROOT/f) for f in ["training/reproduce.py","training/extract.mjs",
                    "training/features.mjs","training/net.py","training/learn.py","experiments/verify_opening.py"]})
    save(OUT/"retrained.json",result)
    print("Reproduced",audit_log,actual["sha256"],result["run"])


if __name__=="__main__":
    reproduce()
