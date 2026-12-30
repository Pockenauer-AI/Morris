# Reconstructing the flying endgame

**E06 · 30 December 2026.** The player can construct the entire 3 against 3 graph solution from the board in one worker. This costs no stored position data. [Measurements and hashes](campaign/e06.json). [Earlier independent M2A solution and teacher audit](THREE_VS_THREE_VERIFICATION.md).

## Claim and domain

Use std-graph-v1 with empty hands, both sides at exactly three stones, either mover. Include all disjoint triples, even setups without a witnessed start. Each mover flies to an empty point. Complete a new mill and take one opposing stone in the same turn. This always wins here, including when all victims are protected. A non-capture leaves another state in the domain, with roles exchanged. Ongoing infinite play draws. No match clock or repetition adjudication enters the graph.

The certified policy wins every forced win as quickly as possible against the slowest legal resistance, delays every forced loss as long as possible against optimal attack and holds every draw. This covers both colors and all replies. It says nothing about reaching this sector, the initial position or arbitrary pre-existing match history.

## Two different constructions

The earlier C++ program stored incoming edges. The browser solver stores none. It ranks the 2,024 triples by increasing mask, uses 158 representatives for the mover and minimizes the opponent over the maps tying on the mover. It verifies the 169,626 valid cells sum to 2,691,920 physical arrangements by orbit size.

Every state with an open pair that can be completed immediately wins in one. All other states have exactly 54 quiet moves. For one such parent orbit of size P, initialize the outstanding count to 54P. To enumerate predecessors of a solved child, undo each possible flight of the previous mover to an empty origin. Skip children where that mover has a mill, as that move would have ended the game. A reverse arc seen once at the representative of an orbit of size C stands for C actual directed arcs across that orbit. This is a count across all parent images, including duplicates. Subtract C for each resolved winning child arc. Subtracting one per reverse arc at a single representative can fail at stabilizers.

A losing child proves a winning parent. Exhausting the outstanding count proves a loss. FIFO propagation visits shorter decisive distances first. Store signed one plus distance, with mover wins positive and draws zero. Distances are in completed turns. The longest win is 25 and the longest loss 26. Of the 169,626 representatives, 140,621 win, 269 draw and 28,736 lose.

## Certificate independent of the retrograde algorithms

[JavaScript verification](../../tests/three.mjs) compares the computed values with the pinned independent graph, checks all images, regenerates every move and compares the actual root selector on every representative. It writes value, reduced distance and policy streams to ignored scratch. No stored teacher value is required at runtime.

[Native forward checker](../../tests/certify_three.cpp) accepts only the byte streams and the M1 rules. It enumerates the entire domain, independently obtains native legal action ordinals and backs up each signed rank. It checks every capture is a terminal loss for the new mover, every quiet action is closed, the first ranked ordinal matches, padding is zero, the nibble representation reconstructs the values and the second policy preserves outcomes. It restores both policies under the inverse maps and checks legality for **5,383,840** literal states including both movers. It also checks the restored full policy attains the claimed rank. The length and four one-bit mutation tests are permanent. An initial mutation to an unused exception on a winning capture exposed a noncanonical encoding. The verifier now requires zero there.

The checks establish more than local outcome consistency. A positive rank has a selected negative successor with strictly smaller absolute rank. From a negative rank **every** successor is positive with smaller absolute rank. The minimum winning and maximum losing distances are attained. Induction therefore proves both termination and the decisive distances. A zero has no losing child and has at least one zero successor. Either player can stay in the residual set or win against a deviation. A perpetual cycle there gives a draw. This proves safe play for both sides.

## Space trade-off

Node 24.12, per-file gzip level 9 and Brotli defaults. These are exact lengths for this ordering. The old egwy7 3v3 file is 49,525 bytes including its own indexing scheme, aliases and headers. Its reader is a separate cost. The scratch formats below assume external indexing and a decoder.

| Content | Raw bytes | gzip | Brotli |
|---|---:|---:|---:|
| Signed outcome and distance | 169,626 | 43,960 | 34,497 |
| WDL alone, two bits | 42,407 | 10,444 | 8,609 |
| Loss distance and draw marker, four bits | 84,813 | 22,309 | 18,280 |
| First optimal ordinal, one byte | 169,626 | 49,096 | 39,498 |
| Same ordinal packed in six bits | 127,220 | 66,411 | 57,819 |
| Outcome policy with winning progress, arbitrary losing resistance | 169,626 | 38,246 | 31,327 |
| Reconstructor plus search and root adapters, additional JS | 5,002 | 2,270 | See release inventory |

A nibble of 0 means win, 14 draw, 1–13 a loss at twice that distance. Recover a winning distance by one ply of legal moves and the losses of children. With 73,038 exceptions to the first capture or first legal move, storing a policy directly still costs more than storing these reduced values. Bit packing also harmed general compression. No lower bound is implied. Reconstructing took 127 ms in the recorded Node run. Typed arrays totaled 2,045,020 bytes during construction, of which 396,704 support lookups. Process memory is higher. Runtime generation trades startup time for download size.

## Match boundary

Inside search the shortcut applies on entry after a capture, where the clock and literal history have reset. The root selector declines a repeated suffix. It uses graph distance to score the 50-quiet-turn clock, allowing a terminal capture on the final turn. A decisive line with strictly descending distance cannot repeat a literal position. Adding earlier clock draws can save a losing player but cannot make that player win by itself. The certificate above concerns the graph. The rest of the player remains approximate.

## Reproduce

From the repository root with the documented Windows build tools, run the following. The small independent solver executable does not query any teacher. Flying stress labels additionally require the local egwy7 reader and E02–E04 artifacts.

```powershell
scripts\build.cmd
scripts\build-teacher.cmd
build\teacher\retro.exe build\teacher\three.bin
python -B tests/certificate.py
python -B experiments/flying.py
python -B experiments/runbench.py endgame --file flying
python -B experiments/runbench.py endgame
```
