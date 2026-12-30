# Nine Men's Morris • M1 standard rules

**M1 resolution, 2026-12-29.** The core uses the geometry and atomic turns below. `std-graph-v1` is the history-free analysis profile, with no WDL prediction for playable positions. `std-match-v1` implements automatic threefold or 50 quiet plies after completed turns. On simultaneous thresholds, decisive outcomes precede repetition, which precedes the quiet rule. Configurable limits and a graph-only path are available. Human-match settings remain provisional. See the [API and board diagram](ENGINE_SPECIFICATION.md) and [results](PERFT_RESULTS.md).

**Purpose.** Freeze the geometry and atomic turn now. Keep adjudication selectable until M2 compares actual teacher responses. The primary evidence is [Gasser §2](https://library.slmath.org/books/Book29/files/gasser.pdf), [Gévay & Danner §I-B](https://arxiv.org/pdf/1408.0032), the [Malom rules](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/Rules.vb#L24-L114) and its [solver move generator](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/movegen.cpp#L401-L460). A rule used to end a match can be absent from a stored value.

## Geometry

Use the [Malom bit numbers](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/MalomAPI/Bitboard.png). Files run from a to g left to right. Rank 7 is at the top. Each row below starts at the left midpoint and runs clockwise. Add the row base to the column number.

| Ring / base | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Outer 0 | a4 | a7 | d7 | g7 | g4 | g1 | d1 | a1 |
| Middle 8 | b4 | b6 | d6 | f6 | f4 | f2 | d2 | b2 |
| Inner 16 | c4 | c5 | d5 | e5 | e4 | e3 | d3 | c3 |

**Edges.** For ring r in 0..2, connect (r,i) to (r,(i+1) mod 8) for all i. For r in {0,1} connect (r,i) to (r+1,i) for i in {0,2,4,6}. Edges are undirected. No diagonals, center point or connection across the central gap. There are 32 edges, with 12 degree-two corners, eight degree-three midpoints and four degree-four midpoints.

**Exhaustive mill triples** (order within a triple is immaterial)

| Outer | Middle | Inner | Radial |
|---|---|---|---|
| 1 2 3 | 9 10 11 | 17 18 19 | 0 8 16 |
| 3 4 5 | 11 12 13 | 19 20 21 | 2 10 18 |
| 5 6 7 | 13 14 15 | 21 22 23 | 4 12 20 |
| 7 0 1 | 15 8 9 | 23 16 17 | 6 14 22 |

Each point belongs to two mills. All 16 geometry transforms map (r,i) to (r′,(s·i+2k) mod 8), with r′ either r or 2−r throughout, s=±1 and k=0..3. This is the square group times inner/outer exchange. Mapping both colors and the mover to a relative perspective is a separate relabeling. Transform actions including victims and invert on return. Test closure, inverses, edge/mill preservation and commutation with every transition.

## Positions, states and actions

- Board = two disjoint unsigned 24-bit occupancy masks W and B. Turn position = board plus reserves hW,hB in 0..9 and side t. For each player, board count + reserve ≤9. Captured count is nine minus that sum.
- Start = (0,0,9,9,White). At ordinary placement boundaries White moves when reserves are equal, Black when hB=hW+1. Both reserves zero permits either mover. These constraints alone cannot certify reachability. Require a replay witness for a “reached” tag. For example, an existing white mill with all nine black stones still on board is incompatible with prior mandatory captures.
- A complete match state adds the exact rules ID, repetition occurrences (or a trace from which to reconstruct them), quiet-ply count if used, and adjudication status. Time controls, if introduced, belong to the match. A UI can hold an unfinished primary move with its prior state, mover and remaining legal victims. It must not change turns, record repetition or query a completed-turn table in that state.
- One **ply** is one completed action (from or null, destination, victim or null). Different legal victims give distinct actions, even when children are symmetry-equivalent. A two-click GUI operation is still one ply. The game has no pass.

## Transition in order

1. Reject terminal states. While the mover has reserve, place one at any empty point and decrement that reserve. There is no sliding during standard placement. Absent early termination, 18 placements exhaust both hands.
2. With both hands empty, move one own stone. With more than three on board use an adjacent empty point. With exactly three, fly to any empty point, adjacent included. Flying is per player and is never unlocked by a small board count during placement.
3. Remove the origin before testing the destination. A newly completed own triple through the destination triggers a mandatory single capture. Completing two triples simultaneously still takes exactly one. A preserved mill elsewhere has no effect. A mill can be opened and reformed on a later turn, including by reversing the previous personal move. Alternating mills may therefore yield successive captures.
4. The victim must be an enemy stone outside every complete enemy mill if any such stone exists. Otherwise any enemy stone on board is eligible. Reserves cannot be taken. Generate one full turn per eligible victim. A mill with no enemy on board uses the [synthetic setup convention](#m1-clarification-of-the-artificial-zero-target-case) and stays outside teacher comparisons.
5. Apply the capture, switch mover once, then test loss for the new mover if board count plus reserve is below three or there is no legal primary move (blocked). A terminal loss has distance zero. A winning capture or block from its parent has distance one. For ordinary play, decide decisive results before optional draws. Never score a temporarily small placement board as lost on board count alone.
6. In a history profile record the completed position and update counters once. A placement or capture resets quiet plies to zero, otherwise increment by one. Repetition compares the *physical*, color-fixed turn position including reserves and mover. Symmetry-equivalent positions need not be repeats. An irreversible event allows discarding older occurrence counts because reserve or total material decreased.

## What “draw” means

| Profile or source | Semantics and intended use |
|---|---|
| `std-graph-v1` (proposed teacher domain) | No history in the key. Win/loss are forced finite outcomes. Infinite play is drawn. Use retrograde fixed-point values and decisive distance for progress. A repeated node during search alone does not establish its global WDL. |
| Gasser §2 and Gévay & Danner §I-B | Describe repeated positions as draws. Those passages do not specify a configurable threefold counter. A first-repeat match can be tested explicitly by drawing at occurrence two, counting the initial position. |
| Malom experiments and GUI | [Table IX discussion](https://arxiv.org/pdf/1408.0032#page=10) uses 50 consecutive plies without placement or capture. [Rules.vb L30](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/Rules.vb#L30) and [Main.vb](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/Main.vb#L1034-L1084) count sliding/flying steps and reset on placement/removal. The GUI checks the threshold before a separate capture step. Test a mill on quiet ply 50 explicitly. The [API](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/MalomAPI/MalomSolutionAccess.vb#L55) initializes the counter to zero. |
| `std-match-v1` (proposed separate benchmark) | Automatic third occurrence or 50 quiet plies, whichever comes first, after the entire turn and decisive checks. This combination is a project proposal. Track repeat-only and quiet-only profiles for sensitivity. |
| [egwy7 rules](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/README.md#L55-L69) | Infinite play is drawn. No historical fields in [Position](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/position.hpp). |

A won board may have only one quiet ply left in a match with a clock. A board-only lookup cannot settle that history. Do not mix profile labels, cache history-dependent results under board-only keys, or call a fixed-ply benchmark cutoff a theoretical draw. Apply a single transform to the entire history when testing equivalent match states.

## Compatibility tests before adopting a teacher

- [Loewer, *Effects of Rule Variations*](https://www.researchgate.net/publication/305413042_The_Effects_of_Rule_Variations_on_Perfect_Play_Databases_for_Nine_Men%27s_Morris) compares permanent mill protection and two captures. All four openings drew in that study, yet individual values can differ. Keep these, no-flying, no-immediate-reclosure, Lasker (mixed placement/motion) and Morabaraba (diagonals, other material) out of the standard profile.
- [Malom GetMoveList](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/PerfectPlayer.vb#L233-L298) expands mill actions over victims. With zero victims it emits none, as in the solver. [GUI MakeMove](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/Main.vb#L1065-L1069) and [egwy7](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/position.hpp#L48-L64) can instead complete the placement. Treat imported zero-target mill cases as unsupported for now. In a legal standard opening the first mill needs three placements and before then the opponent already has stones. After each possible capture the opponent places again before the same mover acts, so a later capturing placement also has a target.
- Initial complete-turn path counts at depths 0–4 are 1, 24, 552, 12,144, 255,024 by falling factorials. At depth 5 add one extra victim choice for each mill-closing sequence, giving 5,100,480 + 16×6×21×20 = **5,140,800**. These are paths, not distinct states. Require a second generator and manual checks before using deeper counts.
- [M1 fixtures](../tests/test_rules.py) include a double closure at 2 with own {1,3,10,18}, mixed protected targets, an all-protected triple, reclosure after an intervening reply, a last placement capture, asymmetric flying, blockade and a third occurrence in a different history. Keep setup fixtures labeled separately from witnessed games. M2 must compare all actions, successors, WDL and decisive distances at supported boundaries.

### M1 clarification of the artificial zero-target case

The M0 restriction on unsupported teacher comparisons still applies. For local research only, when the opponent has no stone on the board, a mill-closing placement completes without removal. No reserve is taken. An example is `000006/000000/77/w` followed by `g7`. The counters record one new mill and zero captures. This convention tests total behavior on synthetic input. No teacher parity is asserted.
