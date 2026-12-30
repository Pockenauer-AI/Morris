"""Arithmetic checks for M0. No move generation, external packages or downloads.

Optional argument: path to the text of the official standard sector-value key.
Counts describe material envelopes, not reachability from the initial position.
"""

import argparse
from collections import Counter
from itertools import product
from math import comb
from pathlib import Path


def orbits():
    """Burnside average of coefficients of product(1 + x^k + y^k) over cycles."""
    total = Counter()
    for direction, rotation, swap in product((-1, 1), range(0, 8, 2), (False, True)):
        perm = [
            8 * (2 - r if swap else r) + (direction * i + rotation) % 8
            for r in range(3) for i in range(8)
        ]
        unseen = set(range(24))
        counts = Counter({(0, 0): 1})
        while unseen:
            i = min(unseen)
            k = 0
            while i in unseen:
                unseen.remove(i)
                k += 1
                i = perm[i]
            new = counts.copy()
            for (a, b), n in counts.items():
                new[a + k, b] += n
                new[a, b + k] += n
            counts = new
        total.update(counts)
    assert all(v % 16 == 0 for v in total.values())
    return {key: n // 16 for key, n in total.items()}


def report(name, sectors, orbit):
    raw = unique = slots = 0
    for a, b, _, _ in sectors:
        ways = comb(24 - a, b)
        raw += comb(24, a) * ways
        unique += orbit[a, b]
        slots += orbit[a, 0] * ways
    print(f"{name}: sectors={len(sectors):,} raw={raw:,} orbits={unique:,} slots={slots:,}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", nargs="?", type=Path)
    args = parser.parse_args()
    orbit = orbits()
    moving = [(a, b, 0, 0) for a, b in product(range(3, 10), repeat=2)]
    placing = []
    for left in range(1, 19):
        u, v = (left + 1) // 2, left // 2
        for a, b in product(range(10 - u), range(10 - v)):
            if min(a + u, b + v) >= 3:
                placing.append((a, b, u, v))
    report("3 vs 3", [(3, 3, 0, 0)], orbit)
    report("moving", moving, orbit)
    report("placing envelope", placing, orbit)
    report("combined envelope", moving + placing, orbit)
    if args.key:
        rows = args.key.read_text(encoding="ascii").splitlines()
        keys = [tuple(map(int, row.split()[:4])) for row in rows[3:] if row.strip()]
        if len(set(keys)) != len(keys) or len(keys) != int(rows[2]):
            raise ValueError("Sector count or uniqueness mismatch")
        report("key envelope", keys, orbit)
        print("Extra vs combined:", len(set(keys) - set(moving + placing)))
        print("Absent vs combined:", len(set(moving + placing) - set(keys)))


if __name__ == "__main__":
    main()
