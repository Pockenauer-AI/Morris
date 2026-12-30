from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from common import family
from agents.pressure import Rank,Arc,likelihood
from reference import State
from differential import Native
from tablebase.egwy7 import Reader


class Check:
    @staticmethod
    def check():
        pass


class PressureTest(unittest.TestCase):
    def test_probabilities(self):
        moves=[Arc(31<<10,7|56<<24,0,-1),Arc(5<<10,7|56<<24,-1,10)]
        p=likelihood(moves)
        self.assertAlmostEqual(sum(p),1)
        self.assertGreater(p[1],p[0])
        self.assertEqual(p,likelihood([Arc(m.action,m.key,1,1) for m in moves]))

    def test_ties(self):
        with Reader(mib=32) as db:
            rank=Rank(db,Native(),Check(),75000)
            for s in (State(),State.parse("00000b/000070/00/w"),State.parse("000015/000068/00/w")):
                k=s.key()
                reference=db.evaluate(k)
                self.assertEqual(reference["status"],"ok")
                ids={x["code"] for x in reference["actions"] if x["distance_optimal"]}
                for method in ("fraction","weighted","second"):
                    self.assertEqual(ids,{a.action for a in rank.order(k,method)})
            with self.assertRaises(TimeoutError):
                Rank(db,Native(),Check(),0).fill([State().key()])


if __name__=="__main__":
    unittest.main()
