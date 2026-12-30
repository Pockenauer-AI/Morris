"""Reproduce the isolated 3v3 certificate and reject corrupted byte streams."""
from pathlib import Path
import tempfile
import subprocess
import json
import time

root=Path(__file__).resolve().parents[1]
folder=root/"build"/"teacher"
exe=root/"build"/"Release"/"certify_three.exe"


def test(folder,expected):
    p=subprocess.run([exe,folder],capture_output=True,timeout=60,text=True)
    message=p.stderr.strip() or p.stdout.strip()
    if p.returncode!=expected or (expected and not message.startswith("rejected:")):
        raise AssertionError((p.returncode,message))
    return message


if __name__=="__main__":
    subprocess.run(["node","tests/three.mjs"],cwd=root,timeout=45,check=True,stdout=subprocess.DEVNULL)
    start=time.monotonic()
    report={"verified":test(folder,0)}
    report["verifySeconds"]=round(time.monotonic()-start,3)
    with tempfile.TemporaryDirectory(dir=root/"build") as temp:
        out=Path(temp)
        for name in ("values","six","nibbles","exceptions"):
            file=name+".packed"
            (out/file).write_bytes((folder/file).read_bytes())
        for name in ("values","six","nibbles","exceptions"):
            path=out/(name+".packed")
            original=path.read_bytes()
            path.write_bytes(bytes((original[0]^1,))+original[1:])
            report[name]=test(out,1)
            path.write_bytes(original)
        (out/"six.packed").write_bytes(b"")
        report["truncation"]=test(out,1)
    print(report)
    (root/"build"/"three-native.json").write_text(json.dumps(report),encoding="utf-8")
