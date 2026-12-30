# A closed four-sector endgame

**30 December 2026.** [Native generation and verification receipts](campaign/endings.json) · [browser reconstruction audit](campaign/browser-four.json) · [3 against 3 proof](COMPACT_THREE.md).

## Claim

In std-graph-v1, after placement with **each player holding either three or four stones on the board**, either color to move, a compact algorithm reconstructs exact outcomes and decisive distances. The claim covers all structurally valid setups in this domain, including artificial ones. It also covers blocked movers as terminal losses. It does not imply a solution from the standard opening or an arbitrary match history.

A player with three flies. A player with four slides to an adjacent point. Closing one or more mills implies one removal in the same turn, subject to the protection rule. Fewer than three stones or no legal action loses, infinite play draws. Without a capture the material remains in this domain. Capturing from four leaves a three-stone opponent. Capturing from three terminates. These alternatives close the strategy under *every* opposing move.

| Mover v opponent | Classes | Wins | Draws | Losses | Longest win / loss | Legal turns on representatives |
|---|---:|---:|---:|---:|---:|---:|
| 3 v 3 | 169,626 | 140,621 | 269 | 28,736 | 25 / 26 | 9,304,570 |
| 3 v 4 | 760,398 | 102,281 | 658,117 | 0 | 33 / — | 39,666,438 |
| 4 v 3 | 760,398 | 75,397 | 681,906 | 3,095 | 1 / 32 | 6,151,495 |
| 4 v 4 | 3,225,597 | 159 | 3,225,409 | 29 | 9 / 8 | 24,833,258 |

In all, 4,916,019 symmetry classes, 79,955,761 legal turns across representatives and 156,804,340 physical turn positions counting both colors. The latter is twice the sum of C(24,m) × C(24−m,n) for m,n in {3,4}. Raw counts do not measure frequency during play. Six 4 v 4 classes have a blocked mover. The many draws in 4 v 4 do not excuse ignoring the few forced decisions.

## Reconstruction and independent proof

[The native constructor](../../agents/endings.cpp) uses its own diagram, combinatorial ranks, symmetry maps and reverse transitions. It links no teacher, compression library or M1 move generator. First solve 3 v 3. Then jointly solve 3 v 4 and 4 v 3, and finally 4 v 4. Each unoriented pair is indexed by the minimum mover mask, then by the minimum opponent mask under the maps giving the first minimum.

Use 0 for draw and ±(d+1) for a mover win or loss in d complete turns. A terminal loss therefore has value −1. Reverse quiet moves by moving the last stone back to a legal previous origin. Exclude destinations with a mill because a capture would be compulsory. Count parallel arcs. One reverse arc on a child representative represents as many actual edges as that child's orbit size. A parent's outstanding count starts at its orbit size times its unresolved actions.

Resolve events by increasing distance. A known capture into a lower-sector loss proposes a win at the backed-up distance. A faster quiet continuation can supersede it. A known winning child removes an escape, with the largest known backed-up distance retained until every escape is gone. A drawn child always leaves an escape. The same monotonicity arguments apply to quiet arcs during reverse propagation. The two orientations of a seven-stone game are interdependent.

[The independent verifier](../../tests/verify_endings.cpp) works only forward with M1. It enumerates masks by integer value and constructs its own index. It reads a signed byte rank, a legal move ordinal, a reduced byte and an outcome byte per representative from four separate streams. Byte 255 is the unique no-action ordinal. It checks lengths, closure, terminal results, rank parity, all successors, the first optimal ordinal, outcomes and reduced-value reconstruction. For every representative it restores the policy under all 16 maps and both colors, verifies legal membership, and transforms the successor back. Stabilizers duplicate some checks. The orbit sum independently covers the full physical count.

At a win, the selected move goes to a loss of smaller absolute rank. At a loss, *every* move goes to a win of smaller absolute rank. The minimum winning and maximum losing distances are attained. Induction on absolute rank proves progress against arbitrary resistance. At a draw there is no losing child and at least one drawing child. Both players can maintain the draw or punish deviations. A perpetual cycle in this set is a draw under the specified rules. These arguments rule out spurious decisive cycles.

The native generator took 4.77 s and forward verification 30.88 s in the recorded run. Sampled process peaks were 66,314,240 and 163,299,328 bytes. Single-bit mutations of each 3 v 3 stream, a changed 4 v 4 policy byte and truncation were rejected. A separate regression requires every generated 3 v 3 signed byte to equal the earlier verified solution.

## Compact implementation

The independent [browser reconstructor](../../agents/four.mjs) exploits two exhaustive facts. With three against four there are no losing positions. With four against three the only wins take a stone immediately. Start from known winning captures by a flyer into 3 v 3. Count remaining escapes for the four-stone slider, then propagate new forced losses to the previous flying positions. A slider with any available winning capture always retains an escape. In 4 v 4 a capture can never lead to a losing child, so wins arise only through quiet moves into losses. Seed blocks and positions with no available quiet action. Reverse each newly established win or loss until no more can be forced.

The 4 v 4 solution has just 188 decisive classes. The program stores them in a map constructed at runtime. It carries no serialized board, label or correction stream. [The test](../../tests/four.mjs) compared every generated rank, first optimal move and complete legal list to the native certificate and checked each rank under all 16 maps. Node 24.12 took 199 ms for 3 v 3 and a further 221 ms for the other three sectors, with a 61,841,408-byte process resident snapshot immediately after construction. The four graph examples in this project are independent setups.

| Stream in representative order | 3 v 3 | 3 v 4 | 4 v 3 | 4 v 4 |
|---|---:|---:|---:|---:|
| Signed rank | 39,152 | 54,214 | 4,383 | 627 |
| First optimal action ordinal | 43,568 | 89,096 | 42,762 | 784 |
| Winning marker, draw marker or half loss distance | 20,682 | 47,790 | 4,379 | 593 |
| Outcome only | 10,445 | 47,790 | 4,126 | 597 |
| Corresponding pinned egwy7 file | 49,525 | 63,003 | 6,567 | 2,630 |

First four rows are compressed bytes using Brotli quality 9, one stream per sector. Reduced code 0 marks a win, 1 a draw and 2+d/2 a loss at even distance d. A single legal ply recovers winning distances from losing children. Table files use their own indexing and headers. Comparing byte lengths alone excludes readers, startup work and memory. In this ordering a complete policy cost more than compressed ranks. Runtime generation eliminates stored positions.

## Reproduce

From the repository root with the documented Windows build tools and local Node and Python environments. Use the existing independent 3 v 3 certificate from `tests/certificate.py`. No database is queried. The driver resolves an external campaign directory through the normal project configuration and checks available space and RAM.

```powershell
scripts\build.cmd
python -B experiments/closed.py 1
python -B experiments/closed.py 2
python -B experiments/closed.py 3
$art = python -B -c "import sys; sys.path.insert(0,'experiments'); from common import OUT; print(OUT)"
node tests/four.mjs $art
```
