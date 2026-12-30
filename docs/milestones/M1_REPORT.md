# M1 · Nine Men's Morris engine and correctness

**29 December 2026 · Local Windows x64 verification · [Run instructions](../../README.md#run-on-windows)**

## 1. Executive summary

**M1 is implementation-complete and ready for M2 qualification.** Confidence is high for the specified rules. Two differently implemented engines agree on 100,000 distinct positions and 10,000 complete games. Independent counting arguments and exhaustive checks over the full mover-relative 3-vs-3 sector add evidence beyond random comparisons. This establishes a local regression baseline. It leaves full reachability, game-theoretic values and teacher compatibility open.

## 2. Implementation status

All 14 local acceptance criteria passed. The core covers placement, sliding, per-player flying, atomic captures, history profiles, undo, validation, canonicalization, hashing and perft. The repository includes an independent reference, C interface, JSON CLI, regression fixtures and performance runner. No teacher dependency, solver, agent, training, client, download or publication was introduced.

## 3. Language choice

C++20 gives standard bit operations, compile-time board definitions and fixed-size value types with an existing x64 compiler. It also provides a small C boundary for Python and potentially WebAssembly. Rust would have required another build path. The Python oracle favors clarity, with a row-ordered 24-character board, explicit diagram triples, copy-based turns and immutable histories. Both use the same formal rules and wire convention.

## 4. Architecture

[Geometry](../ENGINE_SPECIFICATION.md#coordinate-contract) defines 24 points, 32 reciprocal edges and 16 lines. Position-only rules and transitions form the search interface. Match wraps that interface with policy and reversible history. Notation, symmetry and perft are separate consumers. The [C bridge](../../engine/api.h) enumerates legal words and child keys into caller buffers and checks full replay traces. A separate [coordinate map](../../tablebase/coordinates.hpp) translates point numbering. See [component boundaries](../ARCHITECTURE.md).

## 5. Encodings and keys

The [v1 position](../POSITION_ENCODING.md) packs White and Black masks (24 bits each), reserves (4 bits each) and mover (1 bit) into 57 significant bits. Seven high bits are reserved. The exact literal key supports repetition. A deterministic integer mixer serves search bucket selection. The engine recomputes both, avoiding mutable incremental state. A turn contains three 5-bit indices in origin, destination, victim order, with 31 for absent origin or victim and bit 15 clear. `g7xb6` places and captures in one ply. No pending capture is exposed as a new position.

## 6. Exact sizes

| Type | Release sizeof, bytes | Serialized bytes or storage detail |
|---|---:|---|
| Position | 12 | 8 little-endian, board alone 6 |
| Move | 2 | 2 little-endian |
| Undo | 2 | Move only |
| Moves | 652 | Capacity 324 and count |
| Match | 48 | Additional dynamic frame storage per game |

These sizes apply to the measured MSVC ABI. Raw object bytes are unsuitable for interchange.

## 7. Rules and corner cases

[Standard rules](../GAME_RULES.md) require a single removal for a new single or double mill, taking outside enemy mills whenever possible. A preserved mill gives no capture. Closing again on a later move is legal. The mover loses with fewer than three total pieces including reserves, or by blockade. Local consistency includes reserve chronology and terminal bounds. Reachability needs a witness.

- `std-graph-v1` reports immediate losses or ongoing play. It leaves cycles unresolved. `std-match-v1` provisionally draws on the third literal occurrence or 50 quiet half-moves. Each limit can be disabled or varied. Material and blockade precede repetition, then quiet.
- The initial position counts once. Placements including the last, and all captures, reset the quiet counter. A capture from quiet count 49 resets to zero. A quiet blockade wins even at the threshold. Symmetric physical boards can have distinct histories.
- A synthetic placement closing a mill against an empty enemy board completes without removal. No reserve can be captured. M0 found conflicting implementation conventions. Keep this case outside teacher comparisons pending qualification. No public tournament policy is frozen.

## 8. Symmetry

Independent graph backtracking with a mill filter found exactly [16 maps](../SYMMETRIES.md), the eight square symmetries with optional inner/outer exchange (D₄ × C₂). All point images, edges, lines, inverses and 256 ordered compositions passed. Canonicalization minimizes the pair of masks, breaking ties by lowest map ID. Move and victim follow that map and return via its inverse. Color normalization is a separate mover-relative view.

## 9. Make and unmake

Checked entry points reject malformed states and illegal actions. Generated turns can be applied directly without allocation. Undo restores victim, mover, destination, source or hand. Match pops the corresponding key, clock and undo frame. Tests compare fields, keys and historical results in reverse order. Copy-make is also viable with a 12-byte position.

## 10. Test suite and failures

- Release native suite passed in 0.269 s and CTest passed 1/1. Debug assertions passed in 1.810 s. All 14 Python test groups passed in 16.931 s, including diagram, boundaries, adverse inputs, wire vectors, explicit victim sets, reclosure, repetition, draw precedence and perft.
- Every 16-bit word was classified. All 13,272 well-formed moves round-tripped through notation. The rest were rejected. Legal use still depends on the position.
- An early MSVC test build failed because Undo lacked equality and thus disabled frame equality. Adding value equality retained the full history comparison. Final review also identified an unchecked high-bit mask in the direct C++ symmetry lookup. Added input guards and permanent rejection tests before rerunning verification. No remaining failures or suppressed mismatches.

## 11. Differential testing

[Release run](../../tests/differential.py) with seed `20261229` took 46.968 s. There were **zero mismatches** in 100,000 distinct literal keys and 1,745,611 action-to-child comparisons. Checks included encoded captures, phase, terminal state, text round trips and native undo. An additional 10,000 malformed keys with reserved bits, overlapping masks or invalid hands were rejected.

| Origin | Placement | Slide | Fly | Decisive terminal | Total |
|---|---:|---:|---:|---:|---:|
| Legal replay | 18,715 | 46,933 | 8,206 | 1,146 | 75,000 |
| Artificial setup | 5,000 | 5,000 | 10,000 | 5,000 | 25,000 |

The two compared key sets were disjoint. Synthetic means generated without a witness. Positions drawn only by history retain their graph phase. A second Debug run with seed `7501` passed 200 games, 1,500 distinct probes, 26,661 successors and 100 malformed keys in 0.878 s. Counts are separate.

## 12. Randomized and exhaustive coverage

**Randomized.** All 10,000 games finished. The generator rotated between uniform turns, capture preference and mill/threat preference. It replayed 627,173 plies including 96,396 captures. Longest game 361 plies. None reached the 4,096 safety cutoff. Python and native histories agreed on keys, clocks, occurrences and status at each step. The native bridge also checked the complete reverse trace. The outcome counts describe the generator only.

| Limits (quiet, repetitions) | Material loss | Blockade | Repetition | Quiet |
|---|---:|---:|---:|---:|
| Graph (0, 0) | 2,493 | 7 | 0 | 0 |
| (30, 0) | 2,168 | 7 | 0 | 325 |
| (0, 3) | 2,435 | 5 | 60 | 0 |
| Match (50, 3) | 2,315 | 3 | 66 | 116 |

A separate [native sample](../../tests/native.cpp) used MT19937 seed 17011, 250 trajectories capped at 500 plies, 19,328 visited roots and 307,971 make/unmake pairs. Every fourth root was checked under all 16 maps, giving 1,239,536 mapped turn checks. No test budget was reduced.

**Exhaustive.** The planned 3-vs-3 domain had C(24,3) × C(21,3) = 2,691,920 arrangements with empty hands and White representing the mover. At 54 primary moves each, that implied about 145 million checks before expanding victims. The run streamed all arrangements in **13.138 s**. A separate remaining-pair completion test checked every destination and victim against the generator. Every arrangement passed uniqueness, child occupancy, mover, terminal and undo checks across **147,661,920 turns including 3,447,360 captures**. [Counting derivation](../PERFT_RESULTS.md#exhaustive-3-vs-3-count-cross-check).

Each of 169,626 canonical representatives was checked under all 16 maps for action sets, inverse mapping, canonical consistency, successor commutation and terminal results. The 148,873,120 mapped checks include repeated images from stabilizers. This work covers a single mover-relative material sector, without histories, retrograde analysis or a reachability filter. Other sectors and match histories were sampled or tested with fixtures.

## 13. Exact path counts

From the empty board, [complete-turn perft](../PERFT_RESULTS.md) counts paths ending at the requested depth. Earlier terminals count zero unless `--leaf` is set. Counters describe the last ply.

| Depth | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Paths | 1 | 24 | 552 | 12,144 | 255,024 | 5,140,800 | 99,274,176 | 1,873,562,112 |

Both engines agreed through depth 5 and on all frontier counters at depths 1–3 for 13 fixtures. Depth 5 includes 40,320 closing sequences with two victims each. Independent arithmetic extends through depth 6. Depth 7 has a native run and informal published corroboration. The linked notes include the conflicting public depth-6 comment and the derivation used to settle the local count.

## 14. Performance

On the Ryzen 7 8845HS, single-thread MSVC Release medians over seven batches per fixture spanned the following rates. The [full baseline](../ENGINE_BENCHMARKS.md) gives compiler flags, warm-up, fixture composition, ranges, comparisons and hashes.

| Operation | Millions per second across six fixtures |
|---|---:|
| Complete legal lists | 6.28–22.12 |
| Make/unmake pairs with child key | 137.28–171.87 |
| Copy-make with child key | 134.18–174.72 |
| Fixed-color canonicalizations | 20.27–34.96 |
| Pack and mix | 340.99–352.85 |
| Depth-three graph perft leaves | 43.28–60.80 |

The allocating Python reference produced 13.83–49.22 **thousand** lists/s. The native implementation is suitable for high-performance search experiments. Its fast path uses fixed storage and no required history or I/O. Perft counts the frontier directly. Actual evaluated search nodes per second, memory locality in a larger caller and the best update method require a future search benchmark.

## 15. Memory and storage

- Before the last Release run, 2,486 MiB physical RAM and 170.77 GiB disk were available. Compilation and checks ran sequentially. The native benchmark process peaked at 4,231,168 working-set bytes (4.04 MiB). This excludes Python and compilation. History storage grows with played plies and repetition queries scan the reversible suffix.
- Release CLI 57,344 bytes, C DLL 21,504 bytes. These are separate developer entry points using the shared MSVC runtime. The entire local build trees after testing were 1,725,245 bytes Release and 31,240,345 bytes Debug, including intermediates. Generated results are ignored by Git. No standalone client or release size is claimed.
- The snapshot has no Git commit. [Source and artifact fingerprints](../ENGINE_BENCHMARKS.md#run-identity) identify the run. The 20 build, implementation, test and benchmark files total 77,756 bytes. No external package dependencies, datasets or models were added.

## 16. Files created or modified

| Change | Files |
|---|---|
| New build | `CMakeLists.txt`, `scripts/build.cmd` |
| New engine headers in `engine/` | `geometry.hpp`, `position.hpp`, `rules.hpp`, `history.hpp`, `notation.hpp`, `symmetry.hpp`, `perft.hpp` |
| New interfaces | `engine/api.h`, `engine/api.cpp`, `engine/cli.cpp`, `tablebase/coordinates.hpp` |
| New tests in `tests/` | `native.cpp`, `reference.py`, `test_rules.py`, `differential.py`, `perft.json` |
| New benchmarks | `benchmarks/engine.cpp`, `benchmarks/run.py` |
| New documents under `docs/` | `ENGINE_SPECIFICATION.md`, `POSITION_ENCODING.md`, `SYMMETRIES.md`, `PERFT_RESULTS.md`, `ENGINE_BENCHMARKS.md`, `milestones/M1_REPORT.md` |
| Updated | `README.md`, `AGENTS.md`, `docs/GAME_RULES.md`, `docs/ARCHITECTURE.md`, `docs/decisions/DECISION_LOG.md` |

Rules and reference implementations were written independently of teacher code. Point mappings use the [cited diagrams and definitions](../ENGINE_SPECIFICATION.md#coordinate-contract). No GPL implementation was imported. M0 research and report remain available. No staging, remote, installation, external transfer of project artifacts or changes to other projects.

## 17. Build and execution

PowerShell at repository root, using the existing Visual Studio tools and local Python. See [README](../../README.md#run-on-windows) for position input, serialization, profiles and shorter checks.

```powershell
.\scripts\build.cmd
$python = "$HOME\miniconda3\python.exe"
.\build\Release\native_tests.exe
.\build\Release\native_tests.exe --exhaustive
& $python -B tests\test_rules.py
& $python -B tests\differential.py
.\build\Release\morris.exe perft 5 --divide
.\build\Release\morris.exe perft 7
.\build\Release\morris.exe moves --play a7 b6 d7 f6
& $python -B benchmarks\run.py
.\scripts\build.cmd Debug
.\build\Debug\native_tests.exe
& $python -B tests\differential.py --build Debug --seed 7501 --games 200 --reached 1000 --synthetic 500 --malformed 100
```

## 18. Known limitations

Only Windows x64 was built and timed. The standard C++20 core and caller-owned C buffers make a future browser build plausible. WebAssembly compilation, exception handling, 64-bit key exchange, browser memory, size and timing still need tests. The CLI starts fresh history at its root unless replay is supplied. Perft has a depth guard of 64, checked uint64 totals and exponential cost. No proof of reachability or perfect play follows from these checks.

## 19. Risks and remaining verification gaps

Two independent implementations can share a mistaken rule interpretation. Other material sectors, long cycles, artificial inputs and both physical colors across the whole state space have no exhaustive comparison. Reusing an exact position key alone for a history-dependent value can be wrong. Both teachers still need checks against actual lookup behavior for sector coverage, coordinate order, side normalization, rules, distances, terminal signs, ties and draw conventions. Malom additionally needs the correct Ultra-Strong rank/key pairing. Rights remain [open](../LICENSING.md).

## 20. Recommended M2 integration plan

1. On a separate commission, pin each candidate revision and rights for each use. Recheck RAM, free disk and peak scratch. Obtain the [required approvals](../../AGENTS.md#scope-and-stewardship) before large transfer or extraction, peer participation or outreach.
2. Start with the smallest authorized sectors and authenticated manifests. Isolate teacher-specific readers. Test every point, reserve order, both movers, transformations and all legal victims against the M1 suite.
3. Compare root and child WDL in a single perspective, decisive distance in plies, full optimal sets and any draw rank or tie ordering. Include wins, blocks, missing sectors, corrupt records, redirects, quiet boundaries and incompatible histories. Keep unknown results explicit. Minimize each disagreement before expanding coverage.
4. Measure cold and warm lookup cost, storage and peak memory, record supported scope, then decide which teachers qualify. The [roadmap](../ROADMAP.md) requires separate approval for subsequent work.

**Gate status** — Local M1 passed. M2 qualification has not started.
