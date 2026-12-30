"""M2A regression suite. Synthetic corrupt files are generated only in the test directory."""
import ctypes as c
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from reference import State, WIRE_INDEX
from teacher import BIN, setup, probe, egwy
sys.path.insert(0,str(egwy.ROOT / "tablebase"))
from egwy7 import Reader, DLL, ERRORS

def key(text):
    return State.parse(text).key()

def frame(payload):
    z = c.CDLL(str(BIN / "zstd.dll"))
    z.ZSTD_compress.restype = c.c_size_t
    out = c.create_string_buffer(70000)
    size = z.ZSTD_compress(out,len(out),payload,len(payload),1)
    if size>len(out):
        raise ValueError("fixture compression")
    return out.raw[:size]

def fixture(payload=b"\0", escapes=()):
    compressed = frame(payload)
    head = struct.pack("<4sIQQQQQ",b"MTB1",65536,1,1,len(escapes),0,len(compressed))
    return (head + b"".join(struct.pack("<Q",i) for i,v in escapes)
            + b"".join(struct.pack("<H",v) for i,v in escapes) + compressed)

class Framing(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=BIN)
        self.directory = Path(self.temp.name)
        self.file = self.directory / "placing_9_9_0_0.mtb"

    def tearDown(self):
        self.temp.cleanup()

    def read(self, buf):
        self.file.write_bytes(buf)
        with Reader(self.directory,1) as r:
            return r.query(key("start")).record()

    def test_bad_files(self):
        f = fixture()
        tests = [f[:10],f[:-1],b"bad!"+f[4:],f+b"\0",f[:48]+b"!"*10,
                 f[:48]+b"BAD!"+f[52:],fixture(b"\x00\x01"),fixture(b"\xff"),
                 fixture(b"\xff",[(1,255)]),fixture(b"\xff",[(0,254)]),fixture(b"\0",[(0,255)])]
        for offset, val in [(8,0),(8,2**64-1),(16,2**64-1),(24,2**64-1),(32,1),(40,0),(40,2**64-1)]:
            tests.append(f[:offset]+struct.pack("<Q",val)+f[offset+8:])
        for i,buf in enumerate(tests):
            with self.subTest(case=i):
                v=self.read(buf)
                self.assertEqual((v["error"],v["wdl"]),("corrupt",None))
        for buf in [b"MTB9"+f[4:],f[:4]+struct.pack("<I",4096)+f[8:]]:
            self.assertEqual(self.read(buf)["error"],"version")

    def test_decoding_and_overflow(self):
        for v in (0,1,2,3,4,254,255,256,1024,65535):
            r=self.read(fixture(bytes([v])) if v<255 else fixture(b"\xff",[(0,v)]))
            self.assertEqual((r["raw"],r["dtm"],r["wdl"]),
                             (v, v-1 if v else None, (1 if v%2==0 else -1) if v else 0))

    def test_missing_and_partial(self):
        with Reader(self.directory) as db:
            self.assertEqual(db.query(key("start")).record()["error"],"missing")
            self.file.write_bytes(fixture())
            e=db.evaluate(key("start"))
            self.assertEqual(e["status"],"incomplete")
            self.assertEqual(len(e["actions"]),24)
            self.assertTrue(all(a["wdl_optimal"] is None and a["wdl"] is None for a in e["actions"]))
        # A conflicting root must not create labels even with a complete child sector.
        self.file.write_bytes(fixture(b"\x02"))
        (self.directory / "placing_9_8_0_1.mtb").write_bytes(
            (egwy.DB / "placing_9_8_0_1.mtb").read_bytes())
        with Reader(self.directory) as db:
            self.assertEqual(db.evaluate(key("start"))["status"],"inconsistent")
            r=db.query(key("000006/10a000/00/w")).record()
            self.assertEqual((r["wdl"],r["dtm"],r["raw"]),(-1,0,None))

    def test_partial_child_sector(self):
        # A final placement can reach 4v4 or 3v4 after a capture.
        for name in ("placing_1_0_3_4.mtb","moving_4_4.mtb"):
            (self.directory/name).write_bytes((egwy.DB/name).read_bytes())
        with Reader(self.directory) as db:
            e=db.evaluate(key("000f00/800006/01/b"))
            self.assertEqual(e["status"],"incomplete")
            self.assertEqual({a["child"]["error"] for a in e["actions"]},{"ok","missing"})
            self.assertTrue(all(a["distance_optimal"] is None for a in e["actions"]))

class Live(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=Reader(mib=1)
        cls.ref=setup()

    @classmethod
    def tearDownClass(cls):
        cls.ref.ref_close(cls.ref.db)
        cls.db.close()

    def test_vectors(self):
        # Opening and 3v3 values from the pinned reader and retrograde solution.
        for text,sector,slot,raw in [("start",9900,0,0),("00000e/000e00/00/w",33,0,4),
                    ("800006/10a000/00/w",33,68592,2),("0000aa/000055/00/w",44,3280942,1)]:
            p=State.parse(text)
            self.assertEqual(probe(self.ref,p),(slot,raw))
            v=self.db.query(p.key())
            self.assertEqual((v.sector,v.slot,v.raw),(sector,slot,raw))
            self.assertEqual(self.db.raw(sector,slot)["canonical_slot"],slot)

    def test_opening_and_index(self):
        # Single opposing piece on a corner or midpoint maps to one of four
        # row-order minima. Stabilizer ordering must use the opponent too.
        self.assertEqual([self.db.query((1<<i) | (0x198<<48)).slot for i in WIRE_INDEX],
                         [0,1,0,3,4,3,0,1,0,1,4,1,1,4,1,0,1,0,3,4,3,0,1,0])
        e=self.db.evaluate(key("start"))
        self.assertEqual(len(e["actions"]),24)
        self.assertTrue(all(a["wdl_optimal"] and a["distance_optimal"] and a["dtm"] is None
                            for a in e["actions"]))
        self.assertEqual(self.db.raw(33,210140)["error"],"invalid")
        self.assertEqual(self.db.raw(22,0)["error"],"unsupported")
        self.assertEqual(self.db.raw(33,210139)["error"],"ok")

    def test_color_phase_and_history(self):
        a,b=map(key,("800006/10a100/00/w","10a100/800006/00/b"))
        self.assertEqual(self.db.query(a).record(),self.db.query(b).record())
        for text in ("000f00/800006/01/b","000006/000000/77/w","800006/10a100/00/w"):
            p=State.parse(text)
            v=self.db.query(p.key())
            self.assertEqual((v.slot,v.raw),probe(self.ref,p))
        for mode in ("history","variant"):
            v=self.db.query(a,mode).record()
            self.assertEqual((v["error"],v["wdl"]),(mode,None))
        self.assertEqual(self.db.query(1<<63).record()["error"],"invalid")
        # A loss is possible with reserves remaining. No physical (1,1,1,3) table.
        early=State.parse("000001/000e00/11/w")
        self.assertEqual(probe(self.ref,early)[1],1)
        v=self.db.query(early.key()).record()
        self.assertEqual((v["slot"],v["raw"],v["wdl"],v["dtm"]),(None,None,-1,0))
        with self.assertRaises(ValueError):
            self.db.batch([1<<64])

    def test_actions(self):
        e=self.db.evaluate(key("800006/10a000/00/w"))
        self.assertEqual(e["status"],"ok")
        self.assertEqual(sum(a["distance_optimal"] for a in e["actions"]),3)
        self.assertGreater(sum(a["wdl_optimal"] for a in e["actions"]),3)
        for a in e["actions"]:
            v=a["child"]
            self.assertEqual(a["wdl"],-v["wdl"])
            self.assertEqual(a["dtm"],v["dtm"]+1 if v["dtm"] is not None else None)
            self.assertEqual(a["distance_optimal"],a["dtm"]==1)
        self.assertFalse(self.db.evaluate(key("0000aa/000055/00/w"))["actions"])
        self.assertTrue(any(a["degradation"] for a in e["actions"]))

    def test_exact_ties_from_independent_solution(self):
        # M1 masks, solution SHA256 23897697...9415d. Reproduce with m2a.py solve.
        for text,wdl,dtm,best,turn in [
                ("00000b/0000c4/00/w",1,25,1,"a7-g1"),
                ("000015/000068/00/w",-1,26,54,"d7-a1"),
                ("00000e/000610/00/w",0,None,1,"a7-f6")]:
            e=self.db.evaluate(key(text))
            root=e["root"]
            self.assertEqual((e["status"],root["wdl"],root["dtm"]),("ok",wdl,dtm))
            self.assertEqual(sum(a["wdl_optimal"] for a in e["actions"]),best)
            self.assertEqual([a["turn"] for a in e["actions"] if a["distance_optimal"]],[turn])

    def test_batch_and_bound(self):
        self.db.stats(reset=True)
        for i in range(40):
            self.assertEqual(self.db.raw(44,65536*i)["error"],"ok")
        st=self.db.stats()
        self.assertEqual((st["pages"],st["misses"]),(16,40))
        self.db.raw(44,0)
        self.db.raw(44,0)
        st=self.db.stats()
        self.assertEqual((st["misses"],st["hits"]),(41,1))
        keys=[key("start"),key("800006/10a000/00/w"),1<<63,key("000f00/900006/01/b")]*8
        expected=[self.db.query(k).record() for k in keys]
        for order in ["input","block","sector"]:
            self.assertEqual([r.record() for r in self.db.batch(keys,order)],expected)
        self.assertLessEqual(self.db.stats()["handles"],16)

    def test_graph(self):
        subprocess.run([BIN/"retro.exe"],check=True)

if __name__=="__main__":
    unittest.main(verbosity=2)
