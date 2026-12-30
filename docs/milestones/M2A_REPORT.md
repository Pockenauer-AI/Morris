# M2A · Exact tablebase acquisition and independent verification

29 December 2026 · [Qualification evidence](../research/EGWY7_QUALIFICATION.md) · [API and commands](../TABLEBASE_API.md) · [Measurements](../research/TABLEBASE_BENCHMARKS.md)

## 1. Executive summary

**Fully installed. Qualified for local position-only WDL and decisive-distance research.** The independent solver matched every 3-vs-3 result and optimal action set. Sampling found no unresolved discrepancies elsewhere. The exact teacher is suitable for the next authorized experiments. The result gives no global mathematical certificate, history-aware answer or Ultra-Strong draw ordering.

## 2. Installation and qualification status

All 18 M2A acceptance criteria passed within their stated scope. Stage A qualified four small fixtures. Stage B qualified 26 cumulative sectors and their selected transition checks. Stage C completed the remaining download. A second hash pass validated the full inventory. All **425,506** compressed blocks decoded. The [coverage manifest](../research/m2a/coverage.json) separates physical counts, sampled reader and backup results, legal replay origin and the exhaustively solved sector. No required sector is missing.

## 3. Exact upstream revisions

| Source | Revision |
|---|---|
| [Official dataset](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables/tree/a08e2ecd05590ffaf6c045efcac3c5b06b914e10) | `a08e2ecd05590ffaf6c045efcac3c5b06b914e10` |
| [Linked solver and reader](https://github.com/egwy7/nine-mens-morris-solved/tree/686fb579e9c190c313750b965b65f486e3c94047) | `686fb579e9c190c313750b965b65f486e3c94047` |

The [pinned inventory](../../configs/egwy7.json) preserves names, upstream IDs, sizes, retrieval date, card and source archive fingerprints. Local SHA-256 receipts identify observed contents. Upstream integrity checks use 301 Git blob IDs and 245 LFS SHA-256 values. Xet identifiers are retained separately. These comparisons establish byte identity with the pinned publication.

## 4. Downloaded files and sizes

| Phase | Files | Payload bytes |
|---|---:|---:|
| Movement | 49 | 2,983,494,615 |
| Placement | 497 | 6,363,602,576 |
| **Total** | **546** | **9,347,097,191** |

8.71 GiB under `Morris_Data/tablebases/egwy7/<revision>/`. The 10 GiB ceiling was respected. No partials, raw mirror or full duplicate remain. The separate README and attributes entries explain the 548 upstream file count.

## 5. SSD and RAM

Available disk was 170.77 GiB initially and 160.49 GiB at the final regression check, above the 50 GiB floor. Available RAM varied from about 1 GiB to over 5 GiB during work. The final independent solve began with 4,372 MiB available and the last regression check showed 3,586 MiB. Readings are snapshots. [Resource log](../HARDWARE_AND_STORAGE.md).

## 6. Format and indexing

MTB1 stores little-endian lengths, a relative offset array, optional 255 escapes to uint16 values and independent Zstandard frames of up to 65,536 slots. The scan saw zero escapes. Corruption and extension paths used synthetic fixtures. A crucial distinction is **27,860,711,107 physical slots** versus **26,761,357,420 geometric classes**. Stabilizers leave aliases. Reconstruction inverts mover orbit ordinal and opponent colex rank. A unique scan reindexes every reconstructed position and skips aliases.

## 7. Coordinates and symmetry

Normalize the mover and both hands, transform to egwy7 row order and minimize the mover/opponent mask pair there. M1 literal keys retain physical colors. An M1 geometric representative alone is insufficient to identify a teacher offset. The independent graph and upstream geometry agreed on 24 points, 32 edges, 16 mills and 16 permutations. Explicit opening, victim, stabilizer, hand-order and terminal fixtures passed.

## 8. WDL and distance

Zero is a graph draw. For v>0 distance is v−1 completed plies. Odd distance wins and even loses for the mover. Capture and removal are one turn. Winners minimize distance, losers maximize it. The largest stored value was 207. The [206-ply witness](../../tests/long_distance.py) decreased by one at every turn until material loss. This synthetic line would draw at ply 54 under the provisional quiet rule. No start-to-setup reachability or match minimax claim follows.

## 9. Exact teacher API

[Native](../../tablebase/teacher.hpp) and [Python](../../tablebase/egwy7.py) APIs support individual, ordered and sorted batches. WDL, optional DTM, location, raw value, teacher revision and error status remain separate. Strategic rank is unavailable. Invalid input, unsupported variant, history request, missing file, bad format, corruption, I/O failure and incomplete or contradictory action sets are explicit.

All legal turns in the supported graph have either a rule-derived terminal child or a covered successor sector. The evaluator exposes each victim, parent WDL and progress, all WDL maxima, all decisive-distance optima and WDL harm. Draw maxima remain tied. Unknown children suppress full classifications. Exhaustive action verification is limited to 3–3.

## 10. Opening

**Draw. All 24 first placements preserve it.** There is no decisive distance. Each playable point listed in the [M1 diagram](../ENGINE_SPECIFICATION.md#coordinate-contract) is optimal under graph WDL, with no strategic ranking.

## 11. Upstream-reader differential results

The independent reader and original pinned reader agreed on all **324,440 distinct families** across 546 sectors. Tests compared names, indices, raw values, WDL, DTM and complete legal moves. Seed 20261230. Of these, 70,959 came from 1,000 legal games independently replayed in Python over 74,881 plies. Another 253,481 were artificial setups. Separately, 303,475 geometric and 83,625 color checks passed. Equivalence checks are excluded from the distinct count. Native runtime 41.506 s.

## 12. Independent retrograde methodology

[Detailed argument](../research/THREE_VS_THREE_VERIFICATION.md). Enumerated 2,691,920 raw ordered arrangements and 147,661,920 turns with M1. Built 9,304,570 reverse arcs on 169,626 representatives plus a terminal sink, retaining multiplicities. A distance-ordered queue propagated decisive values from terminal loss alone. The closed unresolved choices permit indefinite play. A separate backup pass checked every recurrence. The solver binary has no table reader. Its M1 rules and geometry are shared project dependencies.

## 13. Exhaustive 3-vs-3 results

| Population | Wins | Draws | Losses |
|---|---:|---:|---:|
| Canonical | 140,621 | 269 | 28,736 |
| Physical ordered boards | 2,232,160 | 4,112 | 455,648 |

## 14. Longest 3-vs-3 distances

**25 plies to win, 26 to lose**, attained by 27 and 70 canonical representatives respectively. Draws have no DTM.

## 15. Exact agreement

All 169,626 representative results and all 9,304,570 action classifications agreed. Zero WDL, distance, Bellman or optimal-set mismatches. All 40,514 alias values also agreed. Three independent runs of the same solver produced identical solution bytes. Final solve 11.985 s, separate comparison 4.993 s.

## 16. Bellman consistency

Seed 20261231. All **142,262 roots and 2,575,568 actions** passed. Removing the 17,317 roots shared with the differential run and excluding 3–3 left **124,646 additional families**. The checks included capture availability, unique optimum, broad branching, final placements, drawing witnesses and long decisive paths. Native runtime 67.904 s. There were no missing child sectors.

## 17. Phase and sector coverage

| Check | Placement | Slide | Fly | Sectors |
|---|---:|---:|---:|---:|
| Differential | 240,815 | 71,399 | 12,226 | 546/546 |
| All-child backup sample | 127,513 | 12,642 | 2,107 | 546/546 |

All files and frames received structural verification. Only 3–3 received a separate complete game-theoretic solve. [Verification results](../research/m2a/verification.json) include seeds, raw histogram, sample strata, proof fingerprints and test outcomes.

## 18. Performance

Single-thread Release on Ryzen 7 8845HS, default 32 MiB decoded cache. [Full results](../research/TABLEBASE_BENCHMARKS.md) and [machine-readable runs](../research/m2a/benchmarks.json) give variability, latency percentiles and five budgets. Windows file cache was uncontrolled. The remaining download was active during benchmarking.

| Operation | Measured rate |
|---|---:|
| Index without disk I/O | 10.93 million/s |
| Warm repeated singles | 8.41 million/s |
| First-pass mixed singles | 4,293/s |
| Repeated scattered mixed singles | 10,462/s |
| Block-sorted batches of 8,192 | 8,874 positions/s |
| Full legal-action evaluation | 1,139 roots/s |
| Python batched hot 3–3, 8,192 | 2.55 million/s |

## 19. Memory and storage

Native benchmark peak was 39.37 MiB at the default and 14.29–263.61 MiB across budgets. The final solver peaked at 59,068,416 bytes. The differential native process peaked at 75,661,312 bytes. These figures exclude the OS cache and separate Python processes. Beyond the external tables, local receipts used 135,573 bytes and the ignored teacher build including diagnostics occupied about 16 MB. The independent solution was 1,696,260 bytes.

## 20. Future label generation

Tens of millions of position labels look practical with grouped reads. Native sequential windows with inversion and alias rejection produced 6.94–9.09 million unique pairs/s. At the observed rates, ten million 9–9 window pairs would take about 1.27 seconds of native extraction, dispersed singles about 16 minutes and complete action sets about 2.44 hours. These extrapolations exclude corpus writes and training. Sample windows and legal-play distributions differ substantially. Preserve weighting, reachability tags and family-disjoint splits. No training corpus was created.

## 21. Licensing

The [dataset card](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables) marks MIT. The separate [reader license](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/LICENSE) is MIT with Ege's 2026 notice. Preserve applicable notices. The local Zstandard 1.5.7 library has a BSD three-clause option. Data-specific attribution, derived datasets, training and public weight distribution require separate review. [Rights analysis](../LICENSING.md). Nothing was published.

## 22. Regression results and failures

M1 remained unchanged. Native tests, the exhaustive movement check, 14 Python groups, 100,000 distinct differential probes, 10,000 complete games and depth-seven opening perft (1,873,562,112) passed. M2A passed 11 regression groups, the cyclic-graph CTest and both staged gates.

Initial sandbox network access failed and the authorized HTTPS operations ran through the approved channel. Corrected build quoting, DLL naming, fixture chronology, a partial-coverage fixture mask and a missing import in the receipt exporter. The export failed after successful numerical verification. It was rerun successfully, followed by the chain and sampling steps. The [failure record](../research/EGWY7_QUALIFICATION.md#staging-and-failure-record) describes these corrections. No rule change, unresolved discrepancy or budget reduction was required.

## 23. Files and reproducibility

- Added teacher-specific `tablebase/` CMake build, C++ reader/index/interface, C exports and Python binding. Added `scripts/build-teacher.cmd`, `scripts/egwy.py` and `scripts/m2a.py` plus `configs/egwy7.json`.
- Added upstream, retrograde, comparison, full audit, regression and witness tests under `tests/`. Added reader, window, bridge and sampling tools under `benchmarks/`.
- Added [API](../TABLEBASE_API.md), qualification, proof, benchmark and Malom research documents, compact evidence under `docs/research/m2a/` and this report. Updated README, AGENTS, architecture, licensing, hardware, teacher analysis, decisions and roadmap.
- No commits, staging or remotes. [M1 baseline](M1_BASELINE.sha256) covers all 52 original project files. [M2A source manifest](M2A_SOURCE.sha256) covers 44 current code, build, test and config files. SHA-256 of that manifest is `338b888f469045aa41967ac41968dd2f3a091d0939133a70bdc38776f6519ddf`. Each line contains a lowercase raw-byte SHA-256, two spaces and a repository-relative path. Generated binaries and all table files remain untracked and ignored or external.

## 24. Commands

From PowerShell at the repository root. See [the full guide](../TABLEBASE_API.md) for staged fetch, resume, raw slots, standalone solve, comparison and individual checks. The M1 build is required for CLI notation.

```powershell
$py = "$HOME\miniconda3\python.exe"
& $py -B scripts\egwy.py source
.\scripts\build-teacher.cmd
& $py -B scripts\egwy.py validate C
& $py -B tablebase\egwy7.py query
& $py -B tablebase\egwy7.py moves --pos 00000e/000610/00/w
& $py -B tests\test_teacher.py
& $py -B scripts\m2a.py verify
& $py -B scripts\m2a.py benchmark
& $py -B scripts\m2a.py windows
& $py -B scripts\m2a.py sample
```

## 25. Known limitations

No full independent solve outside 3–3, reachability classifier, public tournament profile, strategic ranking, browser build or agent. Shared geometry and an upstream solution error can survive sampling. A perfection claim would require a precise domain, compatible rules, independently checked complete coverage or a closed strategy certificate, terminal handling, decisive progress, cycle treatment and verification of the deployed policy.

## 26. Malom preparation

[Malom plan](../research/MALOM_INTEGRATION_PLAN.md). M0 torrent metadata and separate key fingerprints matched. The interface preserves space for strategic rank. A later adapter must resolve aliases and use the exact matched sector key and parent correction. An independent practical fallback based on safe-reply scarcity, sector ratios, error likelihood and multi-ply pressure is plausible. It needs separate validation and cannot be equated to Malom's published ordering.

## 27. Risks, blockers and owner decisions

No M2A blocker remains. M2B is technically ready for planning. Its acquisition and integration require separate authorization, data-rights qualification, confirmed transfer mode including any peer uploads, current capacity and key compatibility. No contact or peer participation occurred. No release, upload or training decision was inferred.

## 28. Recommended M2B plan

First clear rights, transfer and scratch requirements. Pin Standard Ultra-Strong with its matching adjusted key, isolate the native reference and verify the smallest useful files. Compare all legal actions, graph WDL, compatible decisive distances and native draw tie groups before scaling. Measure coverage and reader cost independently. **M2A stops here.**
