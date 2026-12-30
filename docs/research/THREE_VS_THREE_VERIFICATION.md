# Exhaustive 3-vs-3 audit

**Result, 29 December 2026.** The independent fixed point agrees with the pinned egwy7 teacher on every mover-relative 3-vs-3 orbit, every decisive distance, and both optimal complete-turn sets. A draw here means the mover can avoid defeat indefinitely and cannot force a finite win. There is no match clock.

## Domain and graph

Choose an ordered pair of disjoint triples. White represents the mover, both reserves are empty and both players fly. [M1](../PERFT_RESULTS.md#exhaustive-3-vs-3-count-cross-check) proved the counting formula and checked action equivariance under the [16 automorphisms](../SYMMETRIES.md). M2A reran those checks. The [independent program](../../tests/retro.cpp) also enumerated all 2,691,920 arrangements and summed 147,661,920 turns. No reachability filter was used.

Every source can reach 18 empty points. A new mill leaves all three opposing stones eligible. The graph checks that removal leaves the new mover at two pieces and an immediate material loss. It checks every quiet child is ongoing, still 3–3 and flying. Normalize the new mover to White and minimize M1 masks over the whole group. Because every image has the same legal labeled transitions up to relabeling, the quotient preserves the minimax recurrences. The solver uses no egwy7 slot IDs or precomputed values.

| Quantity | Count |
|---|---:|
| Canonical nonterminals | 169,626 |
| Shared terminal sink | 1 |
| Distinct legal action occurrences at representatives | 9,304,570 |
| Actions reaching the sink | 217,149 |
| Quiet actions | 9,087,421 |

Different actions can lead to the same representative. Preserve each in the predecessor list and in the remaining out-degree count. Dropping duplicates on only one side would distort losses. A two-pass construction counts incoming arcs then fills contiguous 32-bit predecessor IDs. About 35.5 MiB holds these IDs. Offsets, degrees, queue, positions, flags, hash table and runtime fit within the 128 MiB pre-run allowance. No raw-position adjacency lists are built.

## Fixed point and distance

1. Seed only zero-degree losses with distance 0. Process a FIFO queue of decisive vertices in nondecreasing distance. Check monotonicity at runtime.
2. A predecessor of a loss wins in one more ply. Its first such witness is shortest because all smaller distances have already been processed.
3. For each arc to a known win decrement its unresolved predecessor's remaining count. Reaching zero proves every action loses. The final such child has maximal distance, so adding one gives longest resistance.
4. At exhaustion every unresolved vertex has no losing child and has at least one unresolved child. Staying inside the residual set is possible forever. A deviation to a known winning child lets the other player force a win. Thus neither player can force victory from a residual vertex against optimal defense. Finite truncation plays no role.
5. Regenerate all arcs and recompute each local optimum, including the draw witness condition. Hand-built graphs also test a self-loop with an exit, a closed cycle, an escape from loss, parallel edges, fastest win and slowest loss.

## Observations

| Domain | Win | Draw | Loss | Total |
|---|---:|---:|---:|---:|
| M1 canonical classes | 140,621 | 269 | 28,736 | 169,626 |
| Ordered physical arrangements | 2,232,160 | 4,112 | 455,648 | 2,691,920 |
| MTB1 physical slots | 174,485 | 352 | 35,303 | 210,140 |

Physical arrangement counts weight representatives by 16 divided by their stabilizer order. The physical file contains **40,514 alias slots**. Inverting and recanonicalizing each slot exposed every alias. All their raw values agreed with the independent result. Their multiplicities differ from those of actual board arrangements.

The longest forced win is **25 plies** (27 representatives) and the longest forced loss **26 plies** (70 representatives). Examples from the independent solution, with the original teacher as a second check, are permanent [tests](../../tests/test_teacher.py).

| M1 position | WDL and distance | WDL maxima / 54 | Sole distance optimum or draw |
|---|---|---:|---|
| `00000b/0000c4/00/w` | Win in 25 | 1 | `a7-g1` |
| `000015/000068/00/w` | Loss in 26 | 54 | `d7-a1` |
| `00000e/000610/00/w` | Draw | 1 | `a7-f6` |

## Comparison and reproducibility

Run `scripts/m2a.py solve` first and `scripts/m2a.py compare` separately using [these commands](../TABLEBASE_API.md#verification-and-measurement). The first binary depends only on M1 and the standard/OS runtime. It accepts a single output path. The file contains 169,626 little-endian pairs of M1 key (8 bytes) and signed 16-bit score, +d+1 for win, −d−1 for loss and 0 for draw. It is local scratch, 1,696,260 bytes, SHA-256 `23897697508c36d7c3866c8f26bc536ceb57567f23a4889070d94786f293415d`. Three solves produced identical bytes. The recorded solve took 11.985 s with a 59,068,416-byte peak working set and 4,372 MiB available beforehand. The two earlier bounded runs took 10.760 and 11.151 s, peaking at 59,703,296 and 59,142,144 bytes.

The [separate comparison](../../tests/compare_three.cpp) checked 169,626 WDL values, distance or absence, full Bellman backups and per-turn classifications. It found **zero** disagreements. Across all representative turns 3,314,804 preserve best WDL and 552,024 also preserve decisive progress or a draw. The recorded comparison took 4.993 s. Independent refers to graph construction, algorithm and value computation relative to the upstream solver. M1 move generation and symmetry code are shared with our comparison path. The evidence applies to this bounded rules domain. It cannot certify any larger sector, match history, Malom rank or future agent.
