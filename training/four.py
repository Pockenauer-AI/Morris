"""Explore signed 4-bit per-channel quantization, with optional train-only mean correction."""
import os
for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[name]="1"
from learn import OUT,Watch,SPLIT,REV,save,load,extract,np,WIDTH
import hashlib
import struct
import gzip


def pack(name,suffix,x):
    payload=(OUT/(name+"-32.bin")).read_bytes()
    assert payload[:5]==b"MNN1\x20"
    n=payload[5]
    off=8+2*n
    dims=struct.unpack_from("<"+"H"*n,payload,8)
    result=bytearray(payload[:off])
    result[4]=4
    original=actual=x
    for d,h in zip(dims,dims[1:]):
        w=np.frombuffer(payload,"<f4",h*d,off).reshape(h,d)
        off+=4*h*d
        bias=np.frombuffer(payload,"<f4",h,off)
        off+=4*h
        scale=np.maximum(1e-10,np.max(np.abs(w),axis=1))/7
        q=np.round(w/scale[:,None]).clip(-7,7).astype(np.int8)
        qflat=q.reshape(-1).astype(np.uint8)&15
        assert qflat.size%2==0
        out=original@w.T+bias
        raw=actual@(q*scale[:,None]).T
        corr=(out-raw).mean(axis=0) if suffix else bias
        original=np.maximum(out,0)
        actual=np.maximum(raw+corr,0)
        result+=scale.astype("<f4").tobytes()
        result+=(qflat[::2]|(qflat[1::2]<<4)).tobytes()
        result+=corr.astype("<f4").tobytes()
    assert off==len(payload)
    (OUT/(name+suffix+"-4.bin")).write_bytes(result)
    return dict(bytes=len(result),gzip=len(gzip.compress(result,mtime=0)),sha256=hashlib.sha256(result).hexdigest(),
                calibration_logits_mae=float(np.abs(out-raw-corr).mean()))


if __name__=="__main__":
    w=Watch(120,12<<20)
    base=load()
    base=base[base["split"]!=2]
    allkeys=np.fromfile(OUT/"value-keys.u64",dtype="<u8")
    assert np.array_equal(base["key"],allkeys)
    ids=np.random.default_rng(3581).choice(np.flatnonzero(base["split"]==0),8192,replace=False)
    x=np.memmap(OUT/"value-x.f32",mode="r",dtype="<f4").reshape(-1,WIDTH)[ids]
    results={name+s:pack(name,s,x) for name in ("linear","v24","a12","a24") for s in ("","c")}
    print({k:v["bytes"] for k,v in results.items()})
    save(OUT/"four.json",dict(models=results,split=SPLIT,revision=REV,seed=3581,run=w.record()))
