# M2B verification boundaries

[Release identity](MALOM_QUALIFICATION.md) · [commands](../TABLEBASE_API.md) · [source-only results](m2b/source_tests.json) · [installed comparison](m2b/differential.json)

## Mapping and domains

The [independent diagram](../../tests/reference.py) and compiled [original Standard VB generator](../../scripts/malom_reference.py) agree on 24 points, 32 undirected edges and 16 lines. All 16×24 single-bit transformations were compared with the original native symmetry code. M2A independently tested the row-order mapping. Here we invert each M2A family ID and reindex it before probing either teacher. The two index orders and action codes remain separate.

The adjusted key covers 449 placement sectors and all 49 movement sectors. It excludes 48 of the broad M2A placement envelope, accounting for 22,481 geometric classes. Those artificial material tuples have one or both boards empty. No missing value is a draw. All 70,959 witnessed families from 1,000 M2A games are covered. An arbitrary locally consistent state can still be unsupported.

Across **324,440** M2A families, PerfectPlayer and M1 generated identical turns in 319,873 cases (5,580,169 turns). All 4,567 differences involved artificial positions with no available victim. At `000006/000000/77/w` M1 includes g7 without capture, the PerfectPlayer list omits it. The teacher rejects these. No replay discrepancy occurred. All 6,382 sample families outside the key were explicitly unsupported. This includes the zero-target subset. Do not double-count the exclusions.

## Structural proof for the release inventory

[Scanner](../../tests/malom_scan.cpp) · [per-sector evidence](m2b/scan.json). After independent CRC checks, scanned **27,860,688,626** slots in 532.05 s with other checks running. The pass verified 498 headers, exact sizes, zero-length overflow tables, record domains, decisive parity and all 1,099,353,687 redirects. Each redirect preserves the mover mask and strictly lowers the opponent mask to its stabilizer minimum. Therefore no redirect targets another redirect. Every tagged slot belongs to the set of nonminimal boards. Subtracting these slots matches independent Burnside counts **in every sector**, so the tagged subset exhausts that set. Counts of mathematical families are distinct from literal board or reachability counts.

| Canonical records | Count |
|---|---:|
| Win | 14,344,050,611 |
| Draw | 5,972,971,930 |
| Loss | 6,444,312,398 |
| Total | 26,761,334,939 |

This is a structural and population result. It cannot certify every stored label. The scanner used the initial eight-handle build and reads one file at a time. The later handle bound changes no record logic.

## Independent solution and 3-vs-3

The [M2A proof](THREE_VS_THREE_VERIFICATION.md) was rerun before the comparison. Its teacher-free SHA-256 remained `23897697508c36d7c3866c8f26bc536ceb57567f23a4889070d94786f293415d`. The [live comparison](m2b/three.json) found 169,626 identical family results, WDL and decisive distances. The independent solution counts 140,621 wins, 269 draws and 28,736 losses. Maximum win and loss distances remain 25 and 26. All draws are class 0 here. All **9,304,570** legal action classifications agree. There are 3,314,804 WDL-preserving and 552,024 Strong-optimal actions. All and only the latter are Ultra-Strong maxima in this sector. The [pinned native reference](m2b/physical_three.json) also agreed on all 210,140 physical slots, including the 40,514 redirects.

The earlier [synthetic pass](m2b/synthetic.json) serializes the independent solution into a test-only file. Its [comparison](m2b/synthetic_diff.json) is a harness check. It contributes no independent Malom evidence.

## Other sectors

[Driver](../../scripts/m2b.py) · [sampling](../../tests/malom_audit.cpp) · [witness inputs](m2b/samples.json). M2A differential seed 20261230 and stable family file, M2B seed 632811. Invert egwy7 row-order sector/slot, require the same ID on reindex, preserve witnessed literal positions, otherwise vary geometric orientation and movement color. Each family counted once. Excluding the 6,382 unsupported and 1,155 3-vs-3 sample entries leaves **316,903** additional distinct families in 497 sectors. Total independent family coverage across the two studies is 486,529.

| Population | Counts |
|---|---|
| Origin | 70,354 witnessed, 246,549 synthetic |
| Phase | 234,433 placement, 71,399 sliding, 11,071 flying |
| Mover | 151,359 White, 165,544 Black |
| WDL | 121,587 wins, 111,172 draws, 84,144 losses |
| Stress | 59,016 first-slot redirects, 2,752 decisive distances ≥50 |

Zero mismatches against the original native sector IDs, first index, raw signed fields, resolved index and value, rank adjustment, WDL or decisive distance. Zero egwy7 WDL or decisive distance discrepancies. Sampled up to 72 distinct roots per covered sector outside 3-vs-3. Compared **34,029 complete action lists**, **613,228 turns** and 606,037 separately queried, locally deduplicated nonterminal child probes. The latter are not new independent roots. Original VB turn codes, diagram successors, native raw reads and GUI correction and both comparator modes were exercised in batches. Dense groups classify every pairwise preference including ties. No failed backups, lost ties or unsafe Ultra-Strong best choices. This included 1,995 unique WDL-safe roots, 320 with ≥40 turns, 14,609 with captures available and 3,528 last-placement roots.

[Special cases](m2b/fixtures.json) include 192 full lists, 4,512 turns and 16 blocked inputs across symmetries, separately from independent counts. [Live tests](../../tests/test_malom_live.py) verify the 206-ply egwy7 witness and all its Strong action classifications, with first provisional quiet adjudication at ply 54. An artificial setup and one continuation cannot determine history-sensitive minimax. [Case replays](m2b/cases.json) double-check the strategic examples against native ordering and opponent replies against MTB1.

## Negative tests and remaining scope

[Tests](../../tests/test_malom.py) cover bad keys, headers, truncation, unavailable sectors, explicit incomplete sets, overflow and bad maps, invalid symmetry IDs, self/cyclic redirects, history, chronology, both colors, batch parity, cache bounds and inconsistent backups. The source-only stress test used 25,000 synthetic lists of 24 values to isolate correction and comparator behavior. These are separate from the official full-action count. The only observed rules disagreement was the excluded artificial case. First unexpected numerical differences stop the audit and record a witness in ignored scratch. No unexplained discrepancy was observed. No global proof beyond 3-vs-3, match adjudication claim or client agent follows.
