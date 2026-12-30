"""Single-process, fixed-seed native / Python differential checks."""
import argparse
from collections import Counter
import ctypes as ct
import json
from pathlib import Path
import random
import sys
import time

from reference import Game, State, PAIRS

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261229
U16, U64, UINT, INT = ct.c_uint16, ct.c_uint64, ct.c_uint, ct.c_int
PROFILES = ((50, 3), (30, 0), (0, 3), (0, 0))


class Native:
    def __init__(self, build="Release"):
        name = {"win32": "morris_api.dll", "darwin": "libmorris_api.dylib"}.get(
            sys.platform, "libmorris_api.so")
        self.directory = ROOT / "build" / build
        dll = ct.CDLL(str(self.directory / name))
        self.probe = dll.morris_probe_v1
        self.probe.argtypes = [U64, ct.POINTER(U16), ct.POINTER(U64), INT, ct.POINTER(INT), ct.POINTER(INT)]
        self.probe.restype = INT
        self.replay = dll.morris_replay_v1
        self.replay.argtypes = [U64, UINT, UINT, ct.POINTER(U16), INT, ct.POINTER(U64),
                                ct.POINTER(INT), ct.POINTER(UINT), ct.POINTER(UINT)]
        self.replay.restype = INT
        self.codes, self.keys, self.status = (U16 * 324)(), (U64 * 324)(), INT()
        self.phase = INT()

    def inspect(self, key, capacity=324):
        return self.probe(key, self.codes, self.keys, capacity, ct.byref(self.status), ct.byref(self.phase))

    def compare(self, p, turns):
        n = self.inspect(p.key())
        phase = -1 if p.status(turns) == 1 else ("place", "slide", "fly").index(p.phase())
        expected = {m.code(): p.after(m).key() for m in turns}
        observed = dict(zip(self.codes[:max(n, 0)], self.keys[:max(n, 0)]))
        if (n != len(turns) or n != len(expected) or expected != observed or
                self.status.value != p.status(turns) or self.phase.value != phase or State.parse(p.text()) != p):
            raise AssertionError((p.text(), n, self.status.value, p.status(turns),
                                  self.phase.value, phase,
                                  sorted(expected.items() ^ observed.items())[:5]))

    def compare_game(self, root, limits, moves, expected):
        n = len(moves)
        keys, results = (U64 * (n + 1))(), (INT * (n + 1))()
        clocks, visits = (UINT * (n + 1))(), (UINT * (n + 1))()
        rc = self.replay(root.key(), *limits, (U16 * n)(*moves), n, keys, results, clocks, visits)
        if rc:
            raise AssertionError(("replay", rc))
        for i, row in enumerate(zip(keys, results, clocks, visits)):
            if row != expected[i]:
                raise AssertionError((i, row, expected[i]))


def synthetic(rng, index):
    # Artificial positions satisfy local turn constraints but have no replay witness.
    side = rng.choice("wb")
    kind = index % 5
    w = b = 0
    if kind == 0:
        w = rng.randint(1, 8)
        b = w + int(side == "b")
        counts = [rng.randint(max(0, 3 - h), 9 - h) for h in (w, b)]
    else:
        counts = [rng.randint(4, 9), rng.randint(4, 9)]
        if kind == 1:
            counts = [3, 3]
        if kind == 2:
            counts[side == "b"] = 3
        if kind == 3:
            counts[side == "b"] = 2
    cells = ["w"] * counts[0] + ["b"] * counts[1] + ["."] * (24 - sum(counts))
    rng.shuffle(cells)
    return State("".join(cells), w, b, side).validate()


def choose(rng, state, turns, mode):
    if mode:
        takes = [m for m in turns if m.victim is not None]
        if takes and mode == 1:
            return rng.choice(takes)
        if mode == 2:
            # Seek double closures, then mills, then occupy an enemy threat.
            if takes:
                return rng.choice([m for m in takes if state.closures(m) == 2] or takes)
            enemy = state.enemy
            blocks = [m for m in turns if any(state.board[a] == state.board[b] == enemy
                                              for a, b in PAIRS[m.target])]
            if blocks:
                return rng.choice(blocks)
    return rng.choice(turns)


def run(args):
    rng = random.Random(args.seed)
    native = Native(args.build)
    started = time.perf_counter()
    seen = set()
    outcomes, strata = Counter(), Counter()
    games = plies = checked = caps = successors = 0
    longest = 0
    where = {}
    try:
        # Keep a bounded, disjoint set for full successor comparisons.
        while games < args.games or len(seen) < args.reached:
            limits = PROFILES[games % len(PROFILES)]
            mode = games % 3
            root = State()
            g = Game(root, limits)
            path, expected = [], []
            where = dict(start=root.text(), limits=limits, turns=path, game=games)
            while True:
                p = g.state
                turns = p.turns()
                status = g.status(turns)
                k = p.key()
                expected.append((k, status, g.quiet, g.occurrences()))
                if len(seen) < args.reached and k not in seen:
                    native.compare(p, turns)
                    seen.add(k)
                    successors += len(turns)
                    strata["replay_" + ("terminal" if status in (1, 2) else p.phase())] += 1
                if status:
                    outcomes[str(limits) + "/" + str(status)] += 1
                    break
                if len(path) >= 4096:
                    raise RuntimeError("safety bound reached, game was not scored")
                m = choose(rng, p, turns, mode)
                caps += m.victim is not None
                path.append(m.code())
                g = g.next(m)
            native.compare_game(root, limits, path, expected)
            longest = max(longest, len(path))
            plies += len(path)
            games += 1
            if games % 2000 == 0:
                print(f"{games} games, {plies} plies, {len(seen)} distinct replay positions", flush=True)

        while checked < args.synthetic:
            p = synthetic(rng, checked)
            if p.key() in seen:
                continue
            where = dict(position=p.text(), synthetic=checked)
            turns = p.turns()
            native.compare(p, turns)
            seen.add(p.key())
            successors += len(turns)
            strata["synthetic_" + ("terminal" if not turns else p.phase())] += 1
            checked += 1

        # Guaranteed-invalid reserved bit, shared occupancy or invalid hand.
        for i in range(args.malformed):
            if i % 3 == 0:
                key = rng.getrandbits(57) | (1 << rng.randrange(57, 64))
            elif i % 3 == 1:
                b = 1 << rng.randrange(24)
                key = rng.getrandbits(57) | b | (b << 24)
            else:
                key = rng.getrandbits(48) | rng.randint(10, 15) << 48
            where = dict(malformed=hex(key))
            if native.inspect(key) != -1:
                raise AssertionError(where)
    except Exception as exc:
        # Preserve the first failure, including a replay prefix when history matters.
        target = native.directory / f"mismatch-{args.seed}-{time.time_ns()}.json"
        target.write_text(json.dumps(dict(where, error=str(exc))), encoding="utf-8")
        raise

    print(json.dumps(dict(seed=args.seed, games=games, plies=plies, captures=caps, longest=longest,
                          distinct=len(seen), successors=successors, strata=strata, outcomes=outcomes,
                          malformed=args.malformed, seconds=round(time.perf_counter()-started, 3)),
                     sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", default="Release", choices=["Debug", "Release"])
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--games", type=int, default=10000)
    parser.add_argument("--reached", type=int, default=75000)
    parser.add_argument("--synthetic", type=int, default=25000)
    parser.add_argument("--malformed", type=int, default=10000)
    run(parser.parse_args())
