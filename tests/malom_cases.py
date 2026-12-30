"""Double-check pressure examples and recover the witnessing game prefixes."""
import struct
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from m2b import *
from malom_analysis import pressure


def run():
    data=json.loads((B/"analysis.json").read_bytes())
    totals=Counter()
    examples=data["examples"]
    witnessed={State.parse(e["position"]).key() for e in examples if e["replay"]}
    p=State()
    paths={}
    path=[]
    for word, in struct.iter_unpack("<H",(M2A/"results/diff.bin.witness.bin").read_bytes()):
        if p.key() in witnessed:
            paths[p.text()]=list(path)
            witnessed.remove(p.key())
        if not witnessed:
            break
        if word==65535:
            path=[]
            p=State()
        else:
            path.append(word)
            p=p.after(next(m for m in p.turns() if m.code()==word))
    require(not witnessed,"replay")
    with malom.Reader() as db, egwy7.Reader() as eg:
        roots=[]
        for e in examples:
            pos=State.parse(e["position"])
            roots.append(pos.key())
            for a in e["choices"]:
                move=next(m for m in pos.turns() if m.text()==a["move"])
                k=pos.after(move).key()
                roots.append(k)
                r=eg.evaluate(k)
                matches(k,[r["status"],len(r["actions"]),sum(x["wdl_optimal"] for x in r["actions"])],
                        ["ok",a["replies"],a["safe"]],"egwy7 pressure")
        for k in roots:
            raw_compare(DB,db,[k])
        compare_moves(DB,db,roots,totals)
    emit("cases",dict(paths=paths,**totals))


if __name__=="__main__":
    run()
