"""Fresh self-play distribution. Fit for WDL on training families only."""
from learn import OUT,Watch,SPLIT,REV,save,load,fit,np,ROOT
import hashlib
import subprocess

watch=Watch(480,380<<20,1450)
base=load()
data=np.concatenate([base[base["split"]!=2],load("active"),load("practice")])
assert not np.any(data["split"]==2) and (data["wdl"]>=-1).all()
assert np.unique(data["family"]).size==data.size
data["key"].astype("<u8").tofile(OUT/"extended-keys.u64")
subprocess.run(["node","training/extract.mjs",str(OUT),"extended"],cwd=ROOT,timeout=100,check=True)
x=np.memmap(OUT/"extended-x.f32",mode="r",dtype="<f4").reshape(-1,64)
assert len(x)==len(data)
record=dict(seed=3001,split=SPLIT,revision=REV,input_digest=hashlib.sha256(data.tobytes()).hexdigest(),
            features=hashlib.sha256(x).hexdigest(),models=[])
stages=[]
for split in (0,1):
    ids=np.flatnonzero(data["split"]==split)
    np.random.default_rng(2027).shuffle(ids)
    rows=data[ids]
    stages.append((x[ids],(rows["wdl"].astype(np.int32)+1,rows["dtm"].astype(np.float32))))
print("training, validation",len(stages[0][0]),len(stages[1][0]),flush=True)
del data,base,x
for name,width,hidden in [("g8",44,8),("g12",44,12),("g24",44,24),("s12",64,12),("s24",64,24)]:
    train,test=[(x[:,:width],y) for x,y in stages]
    record["models"].append(fit(name,[width,hidden,3],train,test,18,3001,watch))
    record["run"]=watch.record()
    save(OUT/"distribution.json",record)
print(record["run"])
