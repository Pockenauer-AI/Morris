"""M2B source and synthetic tests. Never writes installed teachers."""
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tablebase.malom import Reader, B, ERRORS, NA
from reference import State, WIRE_INDEX, TRIPLES, NEAR

START = State().key()
FIXTURES = """start 00000e/000800/67/b 900006/000f00/55/w 100006/000e00/66/w
04040a/10a100/55/w 00a000/04040e/44/w 800016/10a100/00/w 80000e/10a100/00/b
800006/10a100/00/w 000006/000f00/00/w 0000aa/000055/00/w 000f00/900006/01/b
941200/42c0a0/22/w 004005/040240/00/w""".split()


def reference(lines, path=B):
    return subprocess.check_output([B/"reference.exe"],cwd=path,
        input=("\n".join(lines)+"\n").encode()).decode().splitlines()


def transform(x,i):
    return sum(1 << (8*(2-p//8 if i&8 else p//8) + ((2*(i&3)+(-p if i&4 else p))%8))
               for p in range(24) if x>>p&1)


def pack(r,d):
    return ((r&4095) | ((d&4095)<<12)).to_bytes(3,"little")


def makefile(path,name,body,overflow=(),version=2):
    data = struct.pack("<iii52x",version,3,12)+body+struct.pack("<i",len(overflow))
    data += b"".join(struct.pack("<ii",*pair) for pair in overflow)
    p = path/("std_"+name+".sec2")
    p.write_bytes(data)
    return p


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=B)
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.key = self.dir/"std.secval"
        shutil.copyfile(B/"std.secval",self.key)

    def test_release_metadata(self):
        from malom_acquire import INFO, pin
        from malom_install import expected, parse_listing
        import hashlib
        info=pin("std.torrent").read_bytes().split(b"4:info",1)[1][:-1]
        self.assertEqual(hashlib.sha1(info).hexdigest(),INFO)
        self.assertEqual(len(info.split(b"6:pieces118840:",1)[1][:-1]),5942*20)
        inventory=expected()
        self.assertEqual((len(inventory),sum(inventory.values())),(499,83582106793))
        for bad in ["..\\escape","C:\\file","f:stream","CON","root\\..\\x","/path","dir\\A."]:
            with self.assertRaises(ValueError):
                parse_listing(f"Path = {bad}\nSize = 1")
        with self.assertRaises(ValueError):
            parse_listing("Path = A\nSize = 1\n\nPath = a\nSize = 3")
        with self.assertRaises(ValueError):
            parse_listing("Path = f\nSize = 3\nSymbolic Link = target")

    def test_geometry_moves(self):
        states = list(map(State.parse,FIXTURES+["000006/000000/77/w"]))
        lines = subprocess.check_output([B/"moves.exe"],input="".join(
            f"{s.key()}\n" for s in states).encode()).decode().splitlines()
        self.assertEqual(len(lines),40+len(states))
        for i,adj in enumerate(NEAR):
            self.assertEqual(int(lines[WIRE_INDEX[i]]),sum(1<<WIRE_INDEX[j] for j in adj))
        self.assertEqual(set(map(int,lines[24:40])),{sum(1<<WIRE_INDEX[i] for i in t) for t in TRIPLES})
        for i,(s,line) in enumerate(zip(states,lines[40:])):
            expected = {m.code() for m in s.turns()}
            got = set(map(int,line.split()))
            if i==len(states)-1:
                self.assertEqual(expected-got,{31+(3<<5)+(31<<10)})
                self.assertFalse(got-expected)
            else:
                self.assertEqual(expected,got,s.text())
        ids = [1,2,3,6,4,5,7,8,9,10,11,14,12,13,15,0]
        self.assertEqual(list(map(int,reference(["G"])[0].split())),
                         [transform(1<<p,i) for i in ids for p in range(24)])

    def test_key_and_inputs(self):
        with Reader(self.dir) as db:
            for k,mode,error in [(START,"history","history"),(START,"variant","variant"),
                    (START,"graph","missing"),(1<<58,"graph","invalid"),
                    (START+(1<<56),"graph","invalid"),(START+1,"graph","invalid"),
                    (State.parse("000006/000000/77/w").key(),"graph","unsupported")]:
                row = db.query(k,mode)
                self.assertEqual((ERRORS[row.error],row.wdl,row.rank),(error,-2,NA))
            self.assertEqual(db.rank(START,"history")[0],"history")
            self.assertEqual(db.query(State.parse("000006/000f00/00/w").key()).dtm,0)
            for args in [(99,1),(9999,0),(3300,-1),(3300,210140)]:
                with self.assertRaises(ValueError):
                    db.inverse(*args)
        with self.assertRaises(RuntimeError):
            db.query(START)
        self.key.write_bytes(self.key.read_bytes().replace(b"-59",b"-58"))
        with self.assertRaisesRegex(ValueError,"corrupt"):
            Reader(self.dir)

    def test_header_escape_and_footer(self):
        for body,overflow,version,expected in [
                (b"",(),2,"corrupt"),(pack(2,2),(),1,"version"),
                (pack(600,0),(),2,"corrupt"),(pack(278,2),(),2,"corrupt"),
                (pack(0,-2048),(),2,"corrupt"),(pack(0,-17),(),2,"corrupt"),
                (pack(0,-16),(),2,"corrupt"),(pack(0,0),[(0,4000)],2,"corrupt"),
                (pack(0,-2048),[(1,4000)],2,"corrupt"),
                (pack(0,-2048),[(0,4000),(0,4001)],2,"corrupt"),
                (pack(0,-2048),[(0,4000)],2,"ok")]:
            makefile(self.dir,"0_0_9_9",body,overflow,version)
            with Reader(self.dir) as db:
                row = db.query(START)
                self.assertEqual(ERRORS[row.error],expected)
                if expected=="ok":
                    self.assertEqual((row.d,row.wdl,row.rank,row.dtm),(4000,0,21,-1))
        self.assertEqual(reference([f"Q {START}"],self.dir)[0].split()[-3:],["0","4000","21"])

    def test_ranking(self):
        # Fabricated child absolute ranks -59,-59,0,+299. First two tie.
        makefile(self.dir,"0_0_9_9",pack(38,4))
        with Reader(self.dir) as db:
            status,v,actions = db.rank(START)
            self.assertEqual((status,len(actions)),("incomplete",24))
            self.assertTrue(all(a.ultra==a.strong==a.safe==-1 for a in actions))
        body = pack(-41,3)*2+pack(18,-3)+pack(317,1)
        makefile(self.dir,"0_1_9_8",body+pack(-41,3)*20)
        with Reader(self.dir) as db:
            status,v,actions = db.rank(START)
            self.assertEqual(status,"ok")
            self.assertEqual((sum(a.safe for a in actions),sum(a.ultra==0 for a in actions)),(23,22))
            self.assertEqual((actions[-1].wdl,actions[-1].dtm),(-1,2))
            self.assertEqual(actions[-2].second,-2)
            line = "R 21 24 "+" ".join(f"{a.child.S} {a.child.r} {a.child.d}" for a in actions)
            self.assertEqual(list(map(int,reference([line])[0].split())),
                [a.ultra for a in actions]+[a.strong for a in actions]+
                [i for a in actions for i in (a.relative,a.second)])
        makefile(self.dir,"0_0_9_9",pack(38,5))
        with Reader(self.dir) as db:
            status,v,actions = db.rank(START)
            self.assertEqual(status,"inconsistent")
            self.assertTrue(all(a.safe==-1 for a in actions))

    def test_redirect(self):
        # Empty mover, one opponent. Inverse rotation maps point 2 to point 0.
        for target in [pack(0,-3),pack(0,88)]:
            makefile(self.dir,"0_1_9_8",target+pack(0,0)+pack(0,-3)+pack(0,1)*21)
            with Reader(self.dir) as db:
                k = db.inverse(198,2)
                v = db.query(k)
                if target==pack(0,-3):
                    self.assertEqual(ERRORS[v.error],"corrupt")
                else:
                    self.assertEqual((v.first,v.slot,v.r,v.d,v.rank),(2,0,0,88,-18))
                    self.assertEqual(reference([f"Q {k}"],self.dir)[0].split()[-3:],["0","88","-18"])

    def test_batch_index(self):
        rng = random.Random(20261230)
        makefile(self.dir,"3_3_0_0",pack(0,1)*210140)
        with Reader(self.dir,1) as db:
            keys = [db.inverse(3300,rng.randrange(210140)) for i in range(1024)]
            keys += [(k>>24)+((k&0xffffff)<<24)+(1<<56) for k in keys]
            keys += [1<<60,START]
            singles = [v.record() for v in map(db.query,keys)]
            for order in ["input","block","sector"]:
                self.assertEqual([v.record() for v in db.batch(keys,order)],singles)
            self.assertEqual(db.batch([], "input")[:],[])
            self.assertLessEqual(db.stats()["pages"]*12288,1<<20)
            self.assertLessEqual(db.stats()["handles"],8)
            refs = reference([f"Q {k}" for k in keys[:-2]],self.dir)
            self.assertEqual([int(line.split()[2]) for line in refs],[db.index(k) for k in keys[:-2]])
            self.assertEqual(singles[:1024],singles[1024:2048])


if __name__=="__main__":
    unittest.main()
