"""Static publication checks using a disposable mock site. Never push or upload."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import release


def sha(data):
    return hashlib.sha256(data).hexdigest()


class OutputTests(unittest.TestCase):
    def setUp(self):
        scratch=tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        base=Path(scratch.name).resolve()
        self.public=base/"public.json"
        self.commit="a"*40
        model=json.loads((release.ROOT/"configs/release-model.json").read_text("utf8"))
        self.files={p:p.encode() for p in ("index.html","_headers","mark.svg","egwy7.txt",
                    "fonts/dm-sans.woff2","fonts/fraunces.woff2","fonts/dm-sans-OFL.txt","fonts/fraunces-OFL.txt")}
        names={}
        for src in ("rules.mjs","worker.mjs","app.mjs","style.css"):
            content=src.encode()
            name=src.replace(".","-"+sha(content)[:16]+".")
            names[src]=name
            self.files[name]=content
        version=sha(json.dumps(names,separators=(",",":")).encode())[:20]
        self.folder=base/"site"/"builds"/version/"public"
        (self.folder/"fonts").mkdir(parents=True)
        for n,b in self.files.items():
            (self.folder/n).write_bytes(b)
        self.m=dict(version=version,public=True,commit=self.commit,names=names,
                    model={k:model[k] for k in ("candidate","bytes","sha256")})
        self.update()
        swap=patch.multiple(release,BUILD=base,PUBLIC=self.public)
        swap.start()
        self.addCleanup(swap.stop)
        self.assertEqual(self.check(),self.m)

    def update(self):
        self.m["files"]={n:dict(bytes=len(b),gzip=len(b),br=len(b),sha256=sha(b))
                         for n,b in self.files.items()}
        for k,items in (("site",self.files),("agent",[self.m["names"][n] for n in ("worker.mjs","rules.mjs")])):
            self.m[k]=dict.fromkeys(("bytes","gzip","br"),sum(len(self.files[n]) for n in items))

    def check(self,expected=None):
        self.public.write_text(json.dumps(self.m),encoding="utf8")
        return release.check_bundle(self.commit,expected)

    def test_public_repository(self):
        repo=dict(id=1518520796,full_name="Pockenauer-AI/Morris",visibility="public",default_branch="main")
        release.check_repo(repo)
        for key,bad in (("id",0),("full_name","other/Morris"),("visibility","private"),("default_branch","dev")):
            with self.subTest(key=key),self.assertRaises(RuntimeError):
                release.check_repo({**repo,key:bad})

    def test_identity(self):
        for key,bad in (("commit","b"*40),("public",False),("version","../other"),("model",{})):
            with self.subTest(key=key),patch.dict(self.m,{key:bad}),self.assertRaises(RuntimeError):
                self.check()

    def test_undeclared_file_and_changed_inventory(self):
        (self.folder/"labels.bin").write_bytes(b"test")
        with self.assertRaisesRegex(RuntimeError,"Unexpected public files"):
            self.check()
        self.files["labels.bin"]=b"test"
        self.update()
        with self.assertRaisesRegex(RuntimeError,"Unexpected public files"):
            self.check()

    def test_changed_worker(self):
        name=self.m["names"]["worker.mjs"]
        b=b"x"*len(self.files[name])
        (self.folder/name).write_bytes(b)
        with self.assertRaisesRegex(RuntimeError,"digest"):
            self.check()
        self.files[name]=b
        self.update()
        with self.assertRaisesRegex(RuntimeError,"fingerprint"):
            self.check()

    def test_changed_after_review(self):
        approved=copy.deepcopy(self.m)
        self.files["index.html"]=b"changed"
        (self.folder/"index.html").write_bytes(self.files["index.html"])
        self.update()
        with self.assertRaisesRegex(RuntimeError,"after review"):
            self.check(approved)

    def test_wrong_totals(self):
        for target in ("agent","site"):
            with self.subTest(target=target),patch.dict(self.m[target],{"bytes":7}),self.assertRaises(RuntimeError):
                self.check()

    def test_unexpected_directory(self):
        (self.folder/"scratch").mkdir()
        with self.assertRaisesRegex(RuntimeError,"Unexpected output directory"):
            self.check()


if __name__=="__main__":
    unittest.main()
