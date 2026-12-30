"""Stage just the owner-authorized winning model. This command never deploys."""
from common import OUT,ROOT,REV,SPLIT,save
from compare import read,validate,choose
from pairs import digest
import argparse
import base64
import json


def promote(eligible):
    cfg=validate()
    out=read("conclusion")
    assert out["games"]==digest(OUT/"final-panel.json")
    assert out["lock"]==digest(ROOT/"configs/contenders.json")
    assert out["selected"]==choose(out["groups"],out["scores"],out["bytes"])[0]
    name=out["selected"]
    if name!=eligible or name not in cfg["candidates"]:
        raise ValueError("Confirm the reviewed candidate identifier")
    if name=="classic-reduce":
        raise ValueError("Use the existing untrained baseline")
    model=name.split("-")[0]
    record={"g12":"distribution","a12":"refine","linear":"value"}[model]
    training=read(record)
    assert training["revision"]==REV and training["split"]==SPLIT
    learned=next(m for m in training["models"] if m["name"]==model)
    path=OUT/(model+"-8.bin")
    b=path.read_bytes()
    assert len(b)==learned["bytes"]["8"]==out["bytes"][name]<=16384
    assert b[:5]==b"MNN1\x08" and digest(path)==cfg["hashes"][model]==learned["sha256"]["8"]
    assert learned["widths"]==([44,3] if model=="linear" else [44,12,3])
    for candidate in cfg["candidates"]:
        assert digest(OUT/("blind-"+candidate+"-answers.jsonl"))==read("blind-"+candidate+"-scores")["sha256"]
        assert read("blind-"+candidate+"-scores")["metrics"]["all"]==out["groups"][candidate]["metrics"]
    target=ROOT/"website/parameters.mjs"
    encoded=base64.b64encode(b).decode("ascii")
    content="export const weights='"+encoded+"';\n"
    if target.read_text("utf8") not in ("export const weights=null;\n",content):
        raise ValueError("Do not overwrite another model")
    release=dict(candidate=name,bytes=len(b),source="egwy7@"+REV,parameters=learned["parameters"],
                 sha256=digest(path),format="MNN1 int8",license="MIT",approved=True,
                 evidence=out["games"],split=SPLIT,training=record,notice=digest(ROOT/"docs/EGWY7_LICENSE.txt"))
    target.write_text(content,"utf8",newline="\n")
    save(ROOT/"configs/release-model.json",release)
    print(release)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for release checks")
    p=argparse.ArgumentParser()
    p.add_argument("reviewed_id")
    promote(p.parse_args().reviewed_id)
