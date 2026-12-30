"""Stress split-one flying states, oversampling long conversion and all draws."""
from common import OUT,ROOT,Watch,partition,save
from sample import load
from labels import action_rows
from differential import Native
from tablebase.egwy7 import Reader
import struct
import random
import hashlib

w=Watch(120,12<<20)
blob=(ROOT/"build"/"teacher"/"three.bin").read_bytes()
assert hashlib.sha256(blob).hexdigest()=="23897697508c36d7c3866c8f26bc536ceb57567f23a4889070d94786f293415d"
bins=[[],[],[],[]]
for k,v in struct.iter_unpack("<Qh",blob):
    if partition(k)==1:
        bins[0 if v==0 else 1 if v<0 else 2 if v>2 else 3].append((abs(v),k))
rng=random.Random(3017)
for b in bins:
    rng.shuffle(b)
    b.sort(key=lambda t:-t[0])
keys=[key for b,n in zip(bins,[len(bins[0]),120,300,30]) for _,key in b[:n]]
rng.shuffle(keys)
data=load()
train=set(data["family"][data["split"]==0].tolist())
with Reader(mib=96) as db:
    rows=[dict(row,source=-33) for row in action_rows(keys,db,Native(),train)]
save(OUT/"flying-roots.json",rows)
print([len(b) for b in bins],len(rows),sum(r["d"] for r in rows),w.record())
