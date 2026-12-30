"""Controlled value retraining. The related test roots are not used for fitting or epoch selection."""
from learn import OUT,Watch,SPLIT,REV,save,load,extract,fit,np,WIDTH
import json
import hashlib

watch=Watch(360,256<<20,1150)
base=load()
extra=load("active")
assert (extra["split"]==0).all() and (extra["wdl"]>=-1).all()
assert not len(np.intersect1d(base["family"],extra["family"]))
data=np.concatenate((base[base["split"]!=2],extra))
x=extract("active",data["key"])
assert len(x)==len(data) and (data["wdl"]>=-1).all()
record=dict(seed=3001,split=SPLIT,revision=REV,input_digest=hashlib.sha256(data.tobytes()).hexdigest(),models=[])
stages=[]
for split in (0,1):
    ids=np.flatnonzero(data["split"]==split)
    np.random.default_rng(2027).shuffle(ids)
    rows=data[ids]
    stages.append((x[ids],(rows["wdl"].astype(np.int32)+1,rows["dtm"].astype(np.float32))))
print("training, validation",len(stages[0][0]),len(stages[1][0]),flush=True)
del data,base,extra,x
for name,layers,epochs in [("al",[3],12),("a12",[12,3],18),("a24",[24,3],18),("a40",[40,3],18)]:
    record["models"].append(fit(name,[WIDTH]+layers,*stages,epochs,3001,watch))
    record["run"]=watch.record()
    save(OUT/"refine.json",record)
print(record["run"])
