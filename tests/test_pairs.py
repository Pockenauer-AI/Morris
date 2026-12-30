from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from pairs import configuration,specification
from judge import bootstrap


class PairsTest(unittest.TestCase):
    def test_candidate(self):
        # Regression for the name of the last proxy shadowing both contenders.
        for key in ["a12-trap","classic-base"]:
            spec=specification("dueltest",key)
            self.assertEqual(spec["tuning"]["model"],key.split("-")[0])
            self.assertNotIn("p64",spec["hashes"])
            self.assertEqual(spec["exact"],key=="a12-trap")
        with self.assertRaises(ValueError):
            specification("dueltest","a12-other")

    def test_cluster(self):
        self.assertEqual(bootstrap([0,1],[0,1]),[0.,0.,0.])
        self.assertEqual(bootstrap([.25]*5),[.25,.25,.25])
        self.assertIsNone(bootstrap([None,1]))


if __name__=="__main__":
    unittest.main()
