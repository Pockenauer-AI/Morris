# What has been solved?

Evidence reviewed 2026-12-29. “Reported” means the authors' computation or experiment. M0 independently checked combinatorics and a few small files, without repeating a solve. See [implementation review](EXISTING_APPROACHES.md) and [teacher audit](TABLEBASE_ANALYSIS.md) for executable evidence.

## The proof and its scope

[Ralph Gasser, *Solving Nine Men's Morris*, `2–6](https://library.slmath.org/books/Book29/files/gasser.pdf) ([1996 journal record](https://doi.org/10.1111/j.1467-8640.1996.tb00251.x)) established a **draw from the empty board** with flying, a single capture even for a double closure, and capture from mills when necessary. The solution uses two different arguments.

1. For movement, group positions by material. Captures move to smaller classes, quiet turns can cycle between the two orientations of a class. Start from known losses and immediate wins. A losing child establishes a win. Once all children win, their parent loses. Track remaining successors and process by distance so a winner can finish quickly and a loser can delay. Remaining unresolved cycles and positions that can sustain a draw receive draw values. Gasser packed counts and results in a single byte during propagation.
2. Placement is finite. An 18-ply alpha-beta proof bounded missing leaves in opposite directions and used one-bit outcome tests. Gasser describes working with 9–9, 9–8 and 8–8 data totaling about 115 MB, a late transposition cache and an intermediate ply-eight frontier (§5). Both bounds meeting at draw proves the root. It does not answer arbitrary off-path openings.

Using [Malom's terminology](https://www.inf.u-szeged.hu/~danner/mills/), ultra-weak means knowing only the root result, weak adds a realizing strategy from the start, strong extends optimal play to every reachable position. Gasser established the root and solved movement strongly. [Gévay & Danner, IEEE TCIAIG 8(3), 2016, pp. 256–267](https://publicatio.bibl.u-szeged.hu/17075/) ([author manuscript](https://arxiv.org/pdf/1408.0032)) describe full-phase solutions and extended starting material. Their “extended” increases coverage. “Ultra-strong” adds practical distinctions within the guaranteed result.

A table of WDL alone needs care in a cyclic game. Choosing any winning successor repeatedly can defer conversion forever. Use a descending distance or an equivalent progress certificate for wins. A strong strategy's guarantee also depends on the specified repetition and move-count rules. See [profiles](../GAME_RULES.md).

## What is being counted

Coordinates and symmetries follow the [board definition](../GAME_RULES.md#geometry). Use mover-relative colors, one side to move, no pending removal, no history. “Envelope” below accepts material constraints without a forward reachability test.

| Quantity | Count | Interpretation |
|---|---:|---|
| Ternary board strings | 282,429,536,481 | 3²⁴, even material above nine |
| Two colors, each 0–9 on board | 143,122,694,691 | Sum C(24,a) C(24−a,b), omitting reserves |
| Moving, each 3–9 | 142,430,121,724 | 49 ordered material pairs before symmetry, includes blocks |
| Moving geometry orbits | 8,904,593,601 | 16 transforms, actual stabilizers counted |
| Placement envelope | 285,596,059,669 | 497 reserve/material sectors before symmetry |
| Placement geometry orbits | 17,856,763,819 | Same 16 transforms |
| Combined geometry orbits | **26,761,357,420** | Reproduces [egwy7's figure](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables) |
| Combined first-mask index slots | 27,860,711,107 | Includes symmetry duplicates of the second mask |
| Standard adjusted key | 26,761,334,939 orbits, 27,860,688,626 slots | Derived from 498 [official key](https://www.inf.u-szeged.hu/~danner/mills/) rows, conditional on one sector per row |
| Gasser's reduced movement count | 7,673,759,269 | §3, after his reductions including exclusions for impossible material/mill patterns. He separately reports 9,074,932,579 hash indices. |
| Gévay & Danner Table I | ~27 billion standard, ~284 billion extended | Rounded authors' counts. Standard W/D/L 53.6/22.3/24.1%, max decisive distance 206 plies. |

**Reproduction.** [count_positions.py](../../scripts/count_positions.py) iterates 16 permutations. For each cycle of length k, a fixed board must color it uniformly. Multiply factors (1+xᵏ+yᵏ), take coefficient (a,b), then average over transforms (Burnside's lemma). This counts full-board orbits. Index slots instead use the orbit count for (a,0) times C(24−a,b), matching the [index design](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/index.hpp#L110-L134). At 3–3 the three counts are 2,691,920 arrangements, 169,626 orbits and 210,140 slots. Dividing by 16 blindly gives the wrong answer.

For placement with t=1…18 reserves left, hands are (ceil(t/2),floor(t/2)). Each side's on-board count plus hand is in [3,9]. Compare [placing.hpp](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/placing.hpp). Pass the path of the unpacked adjusted text key as the optional script argument to count its rows. The key has 49 movement and 449 placement sectors. The 48-sector difference from the larger envelope is only 22,481 orbits. [Malom's sector graph](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/sector_graph.cpp#L34-L56) models possible changes of material, without proving individual boards realizable.

**Exact legal and reachable totals remain open here.** Static material validity, valid turn order, compatibility with past mandatory removals, reachability by some legal path, and reachability under a chosen strategy are different filters. For instance, a white mill and nine black stones on board cannot arise in standard play. Neither envelope counts terminal children with two remaining stones, pending capture states or histories as separate entries. Do not equate Gasser's reductions with a modern full-game reachability enumeration. For experiments retain legal replay witnesses, plus a separate set of synthetic but structurally valid probes. A full forward enumeration would be another project.

## How the ultra-strong solution differs

[Gévay & Danner `II–IV](https://arxiv.org/pdf/1408.0032) normalize the mover and partition by both board and reserve counts. Pair mutually dependent sectors and solve in dependency order. A retrograde queue can merge already solved successor sectors with newly resolved states. Extending the score alphabet lets unresolved stable play in different sectors have different draw ranks. A relative first key brings the current sector's value to zero, permitting the retrograde count mechanism to work. A second key regulates progress or time spent in relatively favorable sectors. [Decoding details](TABLEBASE_ANALYSIS.md#values-and-actions) matter even for selecting one move.

Evidence for practical value is **opponent-dependent**. In [Table IX and §V](https://arxiv.org/pdf/1408.0032#page=10), strong play won 17%, 21%, 17%, 12% across rising alpha-beta node ranges. The WDL-statistics ranking won 57%, 42%, 28%, 25%. A stone-difference variant won 52%, 51%, 36%, 32%. Matches had at least 200 games per setting with colors alternated and a 50-quiet-ply rule. Against site-rated masters the authors report 18/36 vs 11/47 wins. These human games are small observational samples. Even among the tested heuristics, the statistics-based ranking did not dominate. This supports evaluating multiple draw policies and reserving unseen opponents.

## Limits of this search

The named papers, their linked resources, public implementations and searches for network compression, symbolic strategies and reachable counts produced useful comparators. No reviewed work supplied a compact, independently certified all-position ultra-strong client or an exact count for our full history profiles. This is a bounded literature finding, not a novelty claim. Replication of database contents, practical strength and proof coverage remains future work.
