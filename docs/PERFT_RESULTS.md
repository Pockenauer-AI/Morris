# M1 complete-turn perft

Release, 2026-12-29. Run `.\build\Release\morris.exe perft 5 --divide` from the repository root. See [native enumeration](../engine/perft.hpp), [Python oracle](../tests/reference.py), [fixture data](../tests/perft.json) and [automated comparisons](../tests/test_rules.py).

## Definitions

Count sequences of **atomic turns**, including a mandatory victim where eligible. Never reduce the count for a transposition or symmetry. At depth zero every root contributes one, even if terminal. At positive remaining depth a terminal contributes zero by default. `--leaf` counts such a branch once and increments `early`. A terminal reached exactly at target depth is a normal leaf. `--divide` reports the same counters under each distinct first action. There is no first action for depth zero or a terminal root.

Capture, mill and phase counters count turns **entering the requested frontier**. An early leaf contributes none of these. `mills` counts actions forming at least one line and `doubles` is the subset forming two, so total lines formed at that ply are mills + doubles. Distinct victims multiply action counts. Placements + slides + flights = nodes − early. A synthetic closure with zero possible victims counts as a mill without a capture. All counters are unsigned 64-bit, with overflow checked on addition. The 64-ply recursion guard does not imply deep searches are practical.

Default `--profile graph` has no historical draws. `--profile match` uses threefold / 50 quiet plies. `--profile 0,2` means second occurrence only. `--play` retains the actual prefix for history comparisons. No transposition caching in native perft. Python caches at most 16,384 subproblems and keeps history in the key when enabled.

## Empty-board results

| Depth | Exact paths | Captures / mill actions on last ply | Check |
|---:|---:|---:|---|
| 0 | 1 | 0 | Definition, both engines |
| 1 | 24 | 0 | Both, arithmetic |
| 2 | 552 | 0 | Both, arithmetic |
| 3 | 12,144 | 0 | Both, arithmetic |
| 4 | 255,024 | 0 | Both, arithmetic |
| 5 | 5,140,800 | 80,640 | Both, arithmetic |
| 6 | 99,274,176 | 2,277,504 | Native and arithmetic |
| 7 | 1,873,562,112 | 124,104,960 | Native and informal external path-count comparison |

Through depth 4 multiply falling empty-square counts. On ply 5 White can first finish a triple. There are C = 16×3!×21×20 = 40,320 closing sequences, choosing the line, White's play order and two distinct Black points. Each has two victims, so add C to 24×23×22×21×20. Capture actions total 2C.

On ply 6 the 2C capturing paths give Black 20 destinations and no mill (only one Black stone left). The remaining 5,100,480−C prefixes give 19 destinations. To count Black closures in those, choose a Black mill and order, then a disjoint White **nonmill** triple and order. Each mill meets three other lines, leaving exactly 12 disjoint mills. Hence B = 16×6×(C(21,3)−12)×6 = 759,168. Each closure offers three unprotected White victims. The total is 2C×20 + (5,100,480−C)×19 + 2B. Captures equal 3B.

[egwy7's public tests](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/tests/test_movegen.cpp#L33-L36) give the first four values. Its [second test](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/tests/test_reference.cpp#L216-L218) compares two counters through depth 5 without publishing a numeric depth-5 assertion there. [Jacco's 2013 public perft answer](https://stackoverflow.com/questions/15405419/bitboard-representation-for-nine-men-morris-game) lists matching totals through depth 7. A commenter reports a conflicting depth-6 count without enough convention detail to reconcile it. Treat the answer as informal corroboration. No authoritative matching deeper suite was verified. Agreement between local implementations cannot establish teacher parity.

## Additional graph fixtures

These are setup positions, without reachability claims. Both implementations agree on all frontier counters at depths 1–3. Each native divide sums to the expected total. The fixture file stores text and the three totals in that order.

| Fixture | Position | D1 | D2 | D3 | D3 captures |
|---|---|---:|---:|---:|---:|
| Mixed protection | `900006/000f00/55/w` | 16 | 297 | 4,858 | 1,012 |
| Double mill | `04040a/10a100/55/w` | 19 | 417 | 7,380 | 1,784 |
| Late placement | `25840b/c821b0/11/w` | 15 | 179 | 2,732 | 1,673 |
| Last placement | `000f00/900006/01/b` | 16 | 118 | 915 | 22 |
| Dense movement | `25940b/ca21b0/00/w` | 33 | 201 | 3,005 | 1,474 |
| Sparse movement | `800016/10a100/00/w` | 11 | 263 | 1,688 | 68 |
| Both flying | `800006/10a000/00/w` | 56 | 2,962 | 155,350 | 5,253 |
| Only White flying | `800006/10a100/00/w` | 54 | 647 | 33,876 | 1,140 |
| Blocked | `0000aa/000055/00/w` | 0 | 0 | 0 | 0 |
| All protected | `100006/000e00/66/w` | 20 | 343 | 5,545 | 368 |
| No victim | `000006/000000/77/w` | 22 | 462 | 9,240 | 500 |
| Capture-heavy | `c600c6/10ba11/11/w` | 22 | 346 | 2,913 | 40 |

The double-mill fixture has 970 double-closure actions at depth 3. Sparse movement splits into 1,472 slides and 216 flights there. At depth 2 the flying fixture has three early winning captures, so `--leaf` raises 2,962 to 2,965. The blocked root similarly contributes one instead of zero. Tests also compare quiet cutoffs, literal repeats after an imported replay prefix and an exact draw boundary.

## Exhaustive 3-vs-3 count cross-check

The ordered mover-relative envelope is C(24,3)×C(21,3) = 2,691,920. Every arrangement gives 54 primary moves. Each closure adds two paths since all three opponents are eligible. Count closures by choosing a line, its destination, the origin off that line and three enemy stones off those four points. There are 16×3×21×C(20,3) = 1,149,120. Therefore **147,661,920 complete turns** include **3,447,360 captures**. The native exhaustive run obtained both numbers. See [M1 report](milestones/M1_REPORT.md) for what else was checked.
