"""CPU pilots on F1 training only. No Malom access and no final-set loading."""
import os
for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[name]="1"
import argparse
import sys
import time
import hashlib
import json
from pathlib import Path
import subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from common import OUT,Watch,SPLIT,REV,save,ROOT,family,partition
from sample import load
from net import Net,probabilities,wdl_objective,policy_objective
import numpy as np

WIDTH=44


def extract(mode,keys=None):
    if keys is not None:
        keys.astype("<u8").tofile(OUT/(mode+"-keys.u64"))
    subprocess.run(["node","training/extract.mjs",str(OUT),mode],cwd=ROOT,timeout=80,check=True)
    return np.fromfile(OUT/(mode+"-x.f32"),dtype="<f4").reshape(-1,WIDTH)


def score_values(z,y,d):
    p=probabilities(z[:,:3])
    acc=np.argmax(p,axis=1)==y
    recalls=[float(acc[y==k].mean()) for k in range(3)]
    result=dict(accuracy=float(acc.mean()),balanced=float(np.mean(recalls)),recalls=recalls,
                cross_entropy=float(-np.log(p[np.arange(len(y)),y]+1e-20).mean()))
    if z.shape[1]==4:
        prediction=np.expm1(np.clip(3*z[:,3],0,5.5))
        result["mae"]=float(np.abs(d-prediction)[d>0].mean())
    return result


def pack_policy(raw):
    labels=[];offsets=[0];safe=[];progress=[];unique=[]
    for row in raw:
        y,t,w,d=row["y"],row["t"],row["w"],row["d"]
        assert w==max(y) and len(y)==len(t)==len(row["m"])
        ns=y.count(w)
        npg=sum(a==w and b==d for a,b in zip(y,t))
        assert npg>0
        for a,b in zip(y,t):
            safe.append(a==w)
            progress.append(a==w and b==d)
            labels.append(.25*safe[-1]/ns+.75*progress[-1]/npg)
        offsets.append(len(labels))
        unique.append(ns==1)
    target=np.asarray(labels,np.float32)
    offsets=np.asarray(offsets)
    assert np.allclose(np.add.reduceat(target,offsets[:-1]),1.)
    return target,offsets,np.array(safe),np.array(progress),np.array(unique)


def score_policy(z,y):
    target,offsets,safe,prog,unique=y
    loss,_=policy_objective(z,target,offsets)
    picks=np.array([i+z[i:j,0].argmax() for i,j in zip(offsets,offsets[1:])])
    return dict(cross_entropy=loss,safe=float(safe[picks].mean()),progress=float(prog[picks].mean()),
                unique=float(safe[picks[unique]].mean()) if unique.any() else None)


def fit(name,widths,train,test,epochs,seed,watch,policy=False):
    x,y=train
    u,v=test
    assert np.isfinite(x).all()
    mu=x.mean(axis=0,dtype=np.float64).astype(np.float32)
    sd=np.maximum(.15,x.std(axis=0,dtype=np.float64)).astype(np.float32)
    x=(x-mu)/sd
    u=(u-mu)/sd
    rng=np.random.default_rng(seed)
    net=Net(widths,seed)
    start=time.monotonic()
    size=128 if policy else 1024
    n=len(y[1])-1 if policy else len(y[0])
    curve=[]
    top=None
    for epoch in range(epochs):
        lr=(.021 if len(widths)==2 else .0045)*(.18+.82*(1.-epoch/epochs))
        # Permute groups. Variable-length sets remain contiguous within each batch.
        loss=0.
        for batch in rng.permutation((n+size-1)//size):
            i=int(batch*size)
            j=min(i+size,n)
            if policy:
                target,offsets=y[:2]
                lo,hi=offsets[i],offsets[j]
                z=net.forward(x[lo:hi])
                value,grad=policy_objective(z,target[lo:hi],offsets[i:j+1]-lo)
            else:
                z=net.forward(x[i:j])
                value,grad=wdl_objective(z,y[0][i:j],y[1][i:j])
            net.update(grad,lr)
            loss+=value*(j-i)/n
        z=net.forward(u)
        score=score_policy(z,v) if policy else score_values(z,*v)
        assert np.isfinite(score["cross_entropy"])
        curve.append(dict(epoch=epoch+1,loss=loss,**score))
        if top is None or top["cross_entropy"]>score["cross_entropy"]:
            top=dict(epoch=epoch+1,**score)
            sizes=net.export(OUT,name,mu,sd)
            # Tiny reproducible export check. Only development inputs.
            check=net.forward(u[:128])
            np.save(OUT/(name+"-check.npy"),np.c_[test[0][:128],check],allow_pickle=False)
        watch.check()
    counts=sum(p.size for p in net.theta)
    print(name,counts,sizes,top,flush=True)
    return dict(name=name,widths=widths,parameters=counts,seed=seed,curve=curve,best=top,
                seconds=time.monotonic()-start,bytes=sizes,
                sha256={k:hashlib.sha256((OUT/f"{name}-{k}.bin").read_bytes()).hexdigest() for k in sizes})


def values(pilot):
    watch=Watch(360,190<<20,1100)
    data=load("pilot" if pilot else "f1")
    data=data[data["split"]!=2]
    x=extract("pilot-values" if pilot else "value",data["key"])
    assert len(x)==len(data)
    if not pilot:
        # Cached for hard-root mining in the same split only.
        assert not np.any(data["wdl"]==-2)
    stages=[]
    for split in (0,1):
        ids=np.flatnonzero(data["split"]==split)
        np.random.default_rng(2027).shuffle(ids)
        rows=data[ids]
        stages.append((x[ids],(rows["wdl"].astype(np.int32)+1,rows["dtm"].astype(np.float32))))
    train,test=stages
    classes=np.bincount(train[1][0]).astype(float)
    prior=np.broadcast_to(np.log(classes/classes.sum()),(len(test[0]),3))
    record=dict(seed=3001,split=SPLIT,revision=REV,prior=score_values(prior,*test[1]),models=[])
    if pilot:
        candidates=[("pilot-l",[3],6),("pilot-v",[24,3],12)]
    else:
        candidates=[("linear",[3],12),("v24",[24,3],18),("v64",[64,32,3],21),("vd64",[64,32,4],21)]
    for name,layers,epochs in candidates:
        record["models"].append(fit(name,[WIDTH]+layers,train,test,epochs,3001,watch))
        record["run"]=watch.record()
        save(OUT/("pilot-value.json" if pilot else "value.json"),record)
    print(record["run"])


def policy():
    watch=Watch(420,250<<20,1100)
    datasets=[]
    for split,mode in enumerate(("policy","dev")):
        raw=json.loads((OUT/(mode+"-roots.json")).read_text())
        from reference import State
        assert all(partition(family(State.parse(row["pos"]).key()))==split for row in raw)
        y=pack_policy(raw)
        x=extract(mode)
        assert len(x)==len(y[0])
        datasets.append((x,y))
        del raw
    record=dict(seed=3007,split=SPLIT,revision=REV,models=[])
    for name,layers,epochs in [("p0",[1],12),("p24",[24,1],16),("p64",[64,24,1],18)]:
        record["models"].append(fit(name,[WIDTH]+layers,*datasets,epochs,3007,watch,True))
        record["run"]=watch.record()
        save(OUT/"policy.json",record)
    print(record["run"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=["pilot","value","policy"])
    a=p.parse_args()
    if a.task=="policy":
        policy()
    else:
        values(a.task=="pilot")
