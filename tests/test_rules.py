"""Manual fixtures, independent graph enumeration and CLI/reference perft parity."""
from math import comb
import json
from collections import Counter
import os
from pathlib import Path
import subprocess
import unittest

from differential import Native
from reference import Game, State, NEAR, POINTS, TRIPLES, WIRE, WIRE_INDEX, perft

BUILD = os.getenv("MORRIS_BUILD", "Release")
ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "build" / BUILD / ("morris.exe" if os.name == "nt" else "morris")
FIXTURES = json.loads((ROOT / "tests/perft.json").read_text())


def call(*args, fail=False):
    r = subprocess.run([CLI, *map(str, args)], capture_output=True, text=True)
    if fail:
        if r.returncode != 2 or not r.stderr:
            raise AssertionError((args, r))
        return
    if r.returncode:
        raise AssertionError((args, r.stderr))
    return json.loads(r.stdout)


def automorphisms():
    # Exhaustive degree-compatible graph isomorphisms. Choose the most
    # constrained unmapped point first. Test mills separately at the end.
    images = {}
    unused = set(range(24))
    mills = {frozenset(t) for t in TRIPLES}

    def extend():
        if not unused:
            if all(frozenset(images[i] for i in t) in mills for t in TRIPLES):
                yield tuple(WIRE_INDEX[images[POINTS.index(x)]] for x in WIRE)
            return
        a = max(set(range(24)) - images.keys(), key=lambda i: (len(NEAR[i] & images.keys()), len(NEAR[i])))
        for b in sorted(unused):
            if len(NEAR[b]) != len(NEAR[a]):
                continue
            if any((old in NEAR[a]) != (new in NEAR[b]) for old, new in images.items()):
                continue
            images[a] = b
            unused.remove(b)
            yield from extend()
            del images[a]
            unused.add(b)
    return set(extend())


class Geometry(unittest.TestCase):
    def test_graph(self):
        obj = call("geometry")
        self.assertEqual(len(obj["points"]), 24)
        self.assertEqual(sum(map(len, NEAR)), 64)
        self.assertEqual(Counter(map(len, NEAR)), {2: 12, 3: 8, 4: 4})
        self.assertEqual(len(set(map(frozenset, TRIPLES))), 16)
        for i, point in enumerate(obj["points"]):
            j = POINTS.index(WIRE[i])
            self.assertEqual((WIRE[i], j), (point["name"], point["egwy7"]))
            self.assertEqual(point["neighbors"], sum(1 << WIRE_INDEX[k] for k in NEAR[j]))
            self.assertTrue(all(j in NEAR[k] for k in NEAR[j]))
            expected = [sum(1 << WIRE_INDEX[k] for k in t) for t in TRIPLES if j in t]
            self.assertEqual(len(expected), 2)
            self.assertCountEqual(expected, point["mills"])

    def test_group(self):
        found = automorphisms()
        maps = call("geometry")["maps"]
        self.assertEqual(len(found), 16)
        self.assertEqual(found, set(map(tuple, maps)))
        self.assertEqual(len(maps), len(found))


class Rules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native = Native(BUILD)

    def actions(self, text):
        p = State.parse(text)
        legal = p.turns()
        self.native.compare(p, legal)
        raw = call("moves", "--pos", text)["moves"]
        self.assertEqual({m.text(): (m.code(), p.after(m).text()) for m in legal},
                         {m["turn"]: (m["code"], m["child"]) for m in raw})
        return {m["turn"] for m in raw}

    def test_initial(self):
        self.assertEqual(self.actions("start"), set(WIRE))
        for x in WIRE:
            state = call("inspect", "--play", x)
            self.assertEqual(state["sector"], [0, 1, 9, 8])
            self.assertTrue(state["position"].endswith("/89/b"))
        call("moves", "--play", "a7", "a7", fail=True)
        self.assertEqual(call("inspect", "--play", "a7", "b6", "d7", "f6", "g7xb6")["position"],
                         "00000e/000800/67/b")

    def test_mills(self):
        self.assertEqual({s for s in self.actions("900006/000f00/55/w") if s.startswith("g7")}, {"g7xb4"})
        self.assertEqual({s for s in self.actions("100006/000e00/66/w") if s.startswith("g7")},
                         {"g7xb6", "g7xd6", "g7xf6"})
        double = {s for s in self.actions("04040a/10a100/55/w") if s.startswith("d7")}
        self.assertEqual(double, {"d7xb2", "d7xf2", "d7xe4", "d7xb4"})
        # Black has two intersecting mills. All five stones are protected.
        overlap = self.actions("00a000/04040e/44/w")
        self.assertEqual({s for s in overlap if s.startswith("d2")},
                         {"d2xa7", "d2xd7", "d2xg7", "d2xd6", "d2xd5"})
        no_target = self.actions("000006/000000/77/w")
        self.assertIn("g7", no_target)
        for bad in ["g7", "g7xb6", "g7xa7", "a1xb4", "g7xb4xf6"]:
            call("moves", "--pos", "900006/000f00/55/w", "--play", bad, fail=True)

    def test_sliding_and_reclosure(self):
        moves = self.actions("800016/10a100/00/w")
        self.assertIn("g4-g7xe4", moves)
        self.assertNotIn("c3-g7xe4", moves)
        self.assertNotIn("a7-d7", moves)
        self.assertNotIn("b4-a4", moves)
        original = "80000e/10a100/00/w"
        self.assertIn("c3-d3", self.actions(original))  # preserving a mill
        # A move within a line must remove the source before testing the target.
        self.assertIn("d7-g7", self.actions("800016/10a100/00/w"))
        after = call("inspect", "--pos", original, "--play", "g7-g4", "b2-d2", "g4-g7xe4")
        self.assertEqual(after["phase"], "fly")
        self.assertEqual(after["quiet"], 0)

    def test_boundaries(self):
        p = "800006/10a100/00/w"
        self.assertIn("c3-g7xe4", self.actions(p))
        self.assertEqual(call("inspect", "--pos", p, "--play", "c3-a1")["phase"], "slide")
        self.assertEqual(call("inspect", "--pos", "800006/10a000/00/w",
                              "--play", "c3-g7xe4")["status"], "material_loss")
        self.assertEqual(call("inspect", "--pos", "000006/000f00/00/w")["status"], "material_loss")
        self.assertEqual(call("inspect", "--pos", "000006/000f00/55/w")["phase"], "place")
        self.assertFalse(self.actions("0000aa/000055/00/w"))
        self.assertEqual(call("inspect", "--pos", "0000aa/000055/00/w")["status"], "blocked_loss")
        self.assertEqual(call("inspect", "--pos", "000f00/900006/01/b", "--play", "a1")["phase"], "slide")
        self.assertEqual(call("inspect", "--pos", "000f00/900006/01/b", "--play", "g7xb4")["phase"], "fly")

    def test_history(self):
        start = "80000e/10a100/00/w"
        turns = ["c3-d3", "b2-d2", "d3-c3", "d2-b2"]
        for limit, repeat, expected in [("match", 2, "repetition"), ("graph", 2, "ongoing"),
                                         ("4,0", 1, "quiet"), ("0,2", 1, "repetition")]:
            obj = call("inspect", "--pos", start, "--profile", limit, "--play", *turns * repeat)
            self.assertEqual(obj["status"], expected)
            self.assertEqual(obj["occurrences"], 1 + repeat)
        r = call("inspect", "--pos", "0000aa/000451/00/b", "--profile", "1,0", "--play", "d6-d7")
        self.assertEqual(r["status"], "blocked_loss")
        call("moves", "--pos", start, "--profile", "match", "--play", *turns * 2, "c3-d3", fail=True)

    def test_quiet_boundary_and_literal_repetition(self):
        prefix = ["b2-d2", "c3-d3", "d2-b2", "d3-c3"] * 12 + ["b2-d2"]
        args = ["--pos", "800016/10a100/00/b", "--profile", "50,0", "--play", *prefix]
        self.assertEqual(call("inspect", *args)["quiet"], 49)
        self.assertEqual(call("inspect", *args, "c3-d3")["status"], "quiet")
        capture = call("inspect", *args, "g4-g7xe4")
        self.assertEqual((capture["quiet"], capture["status"]), (0, "ongoing"))
        # Two flights mirror the board about the d-file without repeating it.
        root = "004005/040240/00/w"
        image = call("inspect", "--pos", root, "--profile", "0,2", "--play", "a4-g4", "b6-f6")
        self.assertEqual(image["canonical"], call("inspect", "--pos", root)["canonical"])
        self.assertEqual((image["occurrences"], image["status"]), (1, "ongoing"))

    def test_bad_input_and_encoding(self):
        for text in ["0x0200000000000000", "800000/800000/00/w", "000000/000000/89/w",
                     "1000000/000000/99/w", "000000/000000/99/q", "00000g/000000/99/w",
                     "000000/000000/99/b", "000000/000000/00/w", "000001/000000/99/w",
                     "000000/000000/98/b", "000000/000000/999/w", "001fff/00e000/00/w"]:
            call("validate", "--pos", text, fail=True)
            with self.assertRaises(ValueError):
                State.parse(text)
        for text, *_ in FIXTURES.values():
            obj = call("serialize", "--pos", text)
            self.assertEqual(call("validate", "--pos", obj["key"]), obj)
            self.assertEqual(int(obj["key"], 16), State.parse(text).key())
        call("inspect", "--profile", "50,1", fail=True)
        call("perft", "-1", fail=True)
        call("perft", "65", fail=True)
        self.assertEqual(self.native.inspect(State().key(), 23), -2)

    def test_wire_vectors(self):
        vectors = [([], "0x0099000000000000"),
                   (["a4"], "0x0198000000000001"),
                   ("a7 b6 d7 f6 g7xb6".split(), "0x017600080000000e")]
        for path, key in vectors:
            state = call("serialize", *(["--play"] + path if path else []))
            self.assertEqual(state["key"], key)
        for text, move, code in [("start", "a4", 31775), ("000006/000a00/77/w", "g7xb6", 9343),
                                 ("800016/10a100/00/w", "g4-g7xe4", 20580)]:
            obj = call("moves", "--pos", text)
            self.assertEqual([m["code"] for m in obj["moves"] if m["turn"] == move], [code])


class Paths(unittest.TestCase):
    def test_fixtures(self):
        for name, (text, *expected) in FIXTURES.items():
            for d, n in enumerate(expected, 1):
                with self.subTest(name=name, depth=d):
                    obj = call("perft", d, "--pos", text, "--divide")
                    measured = perft(Game(State.parse(text)), d)
                    self.assertEqual(measured["nodes"], n)
                    self.assertEqual(Counter(obj["total"]), measured)
                    total = Counter()
                    for row in obj["divide"].values():
                        total.update(row)
                    self.assertEqual(total, measured)

    def test_opening(self):
        for depth, n in enumerate([1, 24, 552, 12144, 255024, 5140800]):
            native = call("perft", depth)["total"]
            self.assertEqual(native["nodes"], n)
            self.assertEqual(Counter(native), perft(Game(), depth))
        self.assertEqual(native["captures"], 80640)

    def test_depth_six_derivation(self):
        closes_at_five = 16 * 6 * 21 * 20
        no_mill = 24 * 23 * 22 * 21 * 20 - closes_at_five
        closes_at_six = 16 * 6 * (comb(21, 3) - 12) * 6
        total = 2 * closes_at_five * 20 + no_mill * 19 + 2 * closes_at_six
        result = call("perft", 6)["total"]
        self.assertEqual(result["nodes"], total)
        self.assertEqual(result["captures"], 3 * closes_at_six)

    def test_adjudication(self):
        for pos, limits, depth in [("800006/10a000/00/w", (0, 0), 2),
                                   ("0000aa/000055/00/w", (0, 0), 3),
                                   ("800016/10a100/00/w", (1, 0), 3)]:
            for leaf in [False, True]:
                native = call("perft", depth, "--pos", pos, "--profile", "%d,%d" % limits,
                              *(["--leaf"] if leaf else []))
                self.assertEqual(Counter(native["total"]), perft(Game(State.parse(pos), limits), depth, leaf))
        # Replay an existing reversible suffix. The return move is an early draw.
        args = ["--pos", "80000e/10a100/00/w", "--profile", "0,2",
                "--play", "c3-d3", "b2-d2", "d3-c3", "--divide"]
        self.assertEqual(call("perft", 2, *args)["divide"]["d2-b2"]["nodes"], 0)
        self.assertEqual(call("perft", 2, *args, "--leaf")["divide"]["d2-b2"]["early"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
