"""Small paired control suite. Keep permitted full traces external."""
import argparse
from common import OUT,Watch,save,REV
from agents.controls import Control,match,replay
from tablebase.egwy7 import Reader
from tablebase.malom import Reader as Private

def run(full):
    watch=Watch(180,1<<20)
    rows=[]
    pairs=[("random","capture"),("craft","capture"),("safe","strong"),
           ("strong","pressure"),("pressure","craft")]
    if full:
        pairs.append(("private","strong"))
    with Reader(mib=48) as db, Private(mib=8) as ma:
        for i,pair in enumerate(pairs):
            for swap in range(2):
                seats=pair[::-1] if swap else pair
                args=[Control(name,4013+2*i+pair.index(name),db,ma) for name in seats]
                trace={} if "private" not in pair else None
                row=match(*args,trace=trace)
                if trace is not None:
                    replay(trace)
                    save(OUT/f"control-{i}-{swap}.json",trace)
                rows.append(dict(seats=seats,**row))
                print(seats,row["result"],row["plies"],flush=True)
                watch.check()
    save(OUT/"controls.json",dict(version=1,revision=REV,base_seed=4013,rows=rows,run=watch.record()))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--private-comparison",action="store_true")
    run(p.parse_args().private_comparison)
