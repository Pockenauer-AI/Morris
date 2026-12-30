import itertools
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agents.controls import Control,Game,State,Budget,MATCH,match,replay,exact
from experiments.common import family,partition,transform
from tablebase.egwy7 import Reader
from tablebase.malom import Reader as Private


class Controls(unittest.TestCase):
    def setUp(self):
        self.db=Reader(mib=16)
        self.addCleanup(self.db.close)

    def test_support(self):
        for pos,ns,np in [("start",24,24),("00000b/0000c4/00/w",1,1),
                          ("000015/000068/00/w",54,1),("00000e/000610/00/w",1,1)]:
            g=Game(State.parse(pos),MATCH)
            for name,n in (("safe",ns),("strong",np)):
                d=Control(name,9,self.db).choose(g)
                self.assertIn(d.move,d.ties)
                self.assertEqual(len(d.ties),n)
            strong=Control("strong",1,self.db).choose(g)
            pressure=Control("pressure",1,self.db).choose(g)
            self.assertLessEqual(set(pressure.ties),set(strong.ties))

    def test_fails_closed(self):
        with self.assertRaises(TimeoutError):
            Control("strong",1,self.db,budget=Budget(1)).choose(Game())
        with self.assertRaises(ValueError):
            exact(self.db,State(),State().turns()[:-1])
        with self.assertRaises(ValueError):
            Control("random",1).choose(Game(State.parse("000003/000070/00/w")))
        with self.assertRaises(ValueError):
            match(Control("private",9),Control("random",5),trace={})

    def test_private(self):
        with Private(mib=4) as ma:
            d=Control("private",1,self.db,ma).choose(Game())
            self.assertEqual(len(d.ties),24)

    def test_replay(self):
        args=[Control("capture",5),Control("random",6)]
        self.assertEqual(match(*args,cap=1)["result"],"censored")
        rows=[{},{}]
        for row in rows:
            match(Control("random",2),Control("craft",3),trace=row)
            replay(row)
        self.assertEqual(rows[0],rows[1])
        rows[0]["moves"][0]=0
        with self.assertRaises(ValueError):
            replay(rows[0])

    def test_split(self):
        groups=set()
        for a,b in [(11,196),(21,104),(14,1552)]:
            f=family(a|b<<24)
            for s in range(16):
                x,y=transform(a,s),transform(b,s)
                self.assertEqual(f,family(x|y<<24))
                self.assertEqual(f,family(y|x<<24|1<<56))
            groups.add(f)
        self.assertEqual(len(groups),3)
        self.assertTrue(all(0<=partition(f)<3 for f in groups))


if __name__=="__main__":
    unittest.main()
