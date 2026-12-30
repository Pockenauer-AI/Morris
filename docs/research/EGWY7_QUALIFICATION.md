# egwy7 qualification · M2A

**29 December 2026.** [Windows commands](../TABLEBASE_API.md) · [independent 3-vs-3 result](THREE_VS_THREE_VERIFICATION.md) · [measurements](TABLEBASE_BENCHMARKS.md) · [rights](../LICENSING.md)

## Sources and evidence

The [dataset card](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables/blob/a08e2ecd05590ffaf6c045efcac3c5b06b914e10/README.md) names the [solver and reader](https://github.com/egwy7/nine-mens-morris-solved/tree/686fb579e9c190c313750b965b65f486e3c94047). The M2A downloader fetched the [revision tree](https://huggingface.co/api/datasets/egwy7/nine-mens-morris-tables/tree/a08e2ecd05590ffaf6c045efcac3c5b06b914e10?recursive=true&limit=1000), checked the card's Git identity and the project link, and matched every table name against the independently enumerated standard material domain.

| Item | Pin |
|---|---|
| Dataset | `a08e2ecd05590ffaf6c045efcac3c5b06b914e10` |
| Solver, compression and reader | `686fb579e9c190c313750b965b65f486e3c94047` |
| Source ZIP SHA-256, local M0 copy reused after recheck | `83c3e9d7a5e422d266bb381870f4945e9fe4dba2a2a3bafdd5ed9cafa0b93f6c` |
| Pinned card SHA-256 | `bb13e3a585436962ce4e34979145e545cddbdf38f07f388083ed3eb9eb8f3418` |

[Upstream inventory](../../configs/egwy7.json) includes paths and exact sizes for all 548 files, of which README and Git attributes are metadata. For 301 ordinary table blobs, verify Git SHA-1 over the Git blob prefix, decimal length, NUL and contents. For the other 245 compare payload size and LFS SHA-256. The Git object for an LFS entry identifies a pointer. Its Xet identifier is preserved verbatim as separate metadata. Local SHA-256 receipts are additional reproducibility fingerprints. None of these checks proves a game value or authenticates an independent publisher signature.

The [upstream report](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/README.md#how-it-works) describes GPU retrograde sweeps over pairs of movement sectors in increasing material order, then an acyclic placement calculation in increasing remaining-hand total. The author reports independent move tests, symmetry and index counts, local backup checks at every slot, smaller-game search, CPU/GPU comparison and raw-to-packed comparisons. We did not reproduce their GPU solve or access their uncompressed originals.

## Physical format

[Specification](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/pack/include/morris/packed.hpp) · [original implementation](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/pack/packed.cpp) · [our independent reader](../../tablebase/reader.hpp)

The prefix is 32 bytes. All multibyte fields are little-endian. There are no additional reserved bytes, embedded sector name or separate version field. The reader rejects an unsupported magic version or block width. Sector identity therefore depends on the verified filename and manifest as well as internal shape.

| Byte start | Data |
|---|---|
| 0 | Four ASCII bytes `MTB1` |
| 4 | uint32 width 65,536 |
| 8 | uint64 slot count N |
| 16 | uint64 block count B = ceil(N/65,536) |
| 24 | uint64 escape count E |
| 32 | B+1 uint64 offsets relative to payload start, strictly increasing from zero to exact payload length |
| 32 + 8(B+1) | E strictly increasing uint64 absolute slot numbers, then E uint16 values ≥255 |
| 32 + 8(B+1) + 10E | B independent Zstandard frames in order |

Each block yields exactly min(65,536, N − block × 65,536) bytes. Check expected N before allocation, limit offsets to file length, require a single frame with declared content size, check decompression and verify the escape-to-index correspondence in both directions. The 255 marker refers to a value in the escape array, including literal 255. Synthetic regression cases check escapes up to 65,535 and corrupt data. More than 65,536 escapes per sector is explicitly unsupported by this bounded adapter. The reader assumes the pinned packer's compression bound and content-size convention. It offers no generic parser guarantee for other table writers.

## Position to slot

1. A literal [M1 key](../POSITION_ENCODING.md) retains physical colors, turn and both hands. Check local consistency. Normalize the mover to `us`. Order the sector as h,k,a,b for mover hand, opposing hand, mover board and opposing board. For placement h=k (White) or h=k+1 (Black), h>0. Both hands zero allows either color. Require 3≤a+h≤9 and 3≤b+k≤9. The lower bound is for stored states. A mover with total two loses immediately without a physical table.
2. Movement files are `moving_a_b.mtb`. Placement files are `placing_h_k_a_b.mtb`. For each hand sum 1..18 the only valid pair is ceil(sum/2), floor(sum/2). Enumerating the board counts gives 497 placement and 49 movement sectors. Some allowed static combinations have no legal replay. No reachability bit is stored.
3. Translate with the [24-point mapping](../ENGINE_SPECIFICATION.md#coordinate-contract). The fast path combines M1's 16 geometric images and egwy7 numbering in byte lookups. Minimize the **ordered pair of row-order numeric masks**, mover first and opponent second. Minimizing M1 ring-order masks beforehand is insufficient. Stabilizers can require comparing the opponent. Transform IDs need not match between readers. Geometry tests compare sets of actual permutations, every edge and every triple after conversion.
4. Sort all minimal mover masks of size a in increasing numeric order. Their zero-based ordinal j identifies the mover orbit. Remove the mover points from the opponent mask. For its increasing zero-based free-square indices t₁ through t_b, the colex rank is Σ C(tᵢ,i). Then **slot = j × C(24−a,b) + rank**. All indexing and file offsets are 64-bit. Compare [our index](../../tablebase/index.hpp) with [upstream](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/index.hpp).
5. Inversion divides by C(24−a,b), takes the representative for the quotient and greedily unpacks the remainder from high free points downward. Physical slot sampling weights symmetric copies. A unique canonical scan skips any reconstructed position that reindexes elsewhere. With no mover pieces in the opening, the first opposing point can canonicalize to slot 0, 1, 3 or 4. In 3–3 the contiguous lowest two row triples give M1 `00000e/000e00/00/w` and slot zero.

| Domain | Files | Compressed bytes | Physical slots | Geometric classes |
|---|---:|---:|---:|---:|
| Movement | 49 | 2,983,494,615 | 9,193,626,407 | 8,904,593,601 |
| Placement | 497 | 6,363,602,576 | 18,667,084,700 | 17,856,763,819 |
| Total | 546 | 9,347,097,191 | 27,860,711,107 | 26,761,357,420 |

The card's 26.76 billion figure counts classes. The larger slot total follows independently from [M0 Burnside counting](../../scripts/count_positions.py). Mover stabilizers leave aliases. Slot-level statistics cannot be interpreted as orbit-uniform, arrangement-uniform or game frequencies.

## Rule contract

The [pinned game code](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/position.hpp) and [value functions](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/value.hpp) support nine stones per side, one turn including any capture, protected stones unless all are protected, a single removal on double closure, per-player flying at three, total material below three and blockage. Zero-target artificial placement closes without a victim, as in M1. Terminal detection must precede further generation. The original lookup synthesizes a material loss. Blocked losses also occur in stored files. No M1 core change was needed.

Resolved integer 0 is a graph draw, without distance. For a positive v, d=v−1 plies. Odd d wins and even d loses from the mover's perspective. Value 1 is a terminal loss. Infinite optimal play draws. A winning parent has a losing child and chooses the smallest such d plus one. If every child wins, the parent loses and chooses the largest d plus one. Otherwise a drawing child must exist and none may lose. These are complete-turn recurrences, with all victims treated separately. The [action interface](../TABLEBASE_API.md#complete-action-values) preserves ties. The initial board and all 24 first placements return value 0. No first move receives a strategic preference here.

Neither threefold repetition nor a 50-quiet-ply counter enters the teacher. A match can have an earlier decisive or drawn verdict. A query for an exact match-history value is rejected. Malom history behavior remains open.

## Staging and failure record

A compared four files (49,713 bytes) including 3–3, the initial board and the two next hand levels. The gate checked Git identities, all frame contents and offsets, independently expected dimensions, smallest-slot fixtures, coordinate structures, all initial choices and 32 sampled 3–3 backups. B expanded to 26 files (485,354,441 bytes), including 9–9, 8–9, asymmetric movement and late placement transitions. It repeated the structural checks and compared 352 sampled backups using Python moves and the pinned C++ reader (seed 273). B's first run rejected a generated Black turn with equal nonempty hands. Corrected the generator to use White, repeated B and only then opened the full transfer.

The standalone comparison binary initially failed to load because the local import library requests `zstd.dll` even though the library filename includes `lib`. The build now copies the correct runtime name. An early shell quoting error in the build helper was also fixed. A partial-coverage regression initially supplied a 4–4 final placement to a 3–4 test directory and correctly returned missing root. Corrected the test mask to exercise a present root and a missing child. All test fixtures classified as setup cases remain separate from witnessed games.

## Installation and full structural result

C fetched the remaining files with four HTTPS workers, using same-directory `.part` files, range resume, retries with exponential backoff and atomic finalization. All 546 table paths and their sizes matched after an independent second local hash pass. No partials or unknown table files remained. Receipts cover 17:14:20 to 17:53:56 UTC. The [coverage file](m2a/coverage.json) stores each observed SHA-256, verification method, timestamps, shape, extrema and sample counts by filename. The [verification record](m2a/verification.json) retains binary identities, run summaries and a physical-value histogram. The reference ZIP, local fingerprints and upstream identifiers serve different purposes.

The native scan read and decompressed **425,506 blocks**, including all partial tails, with zero structural failures or escapes. It took 151.916 s and peaked at 7,450,624 working-set bytes. Minimum and maximum resolved values were 0 and 207. The sums below count physical slots with all aliases included.

| Phase | Win | Draw | Loss |
|---|---:|---:|---:|
| Movement | 4,404,835,108 | 1,903,234,933 | 2,885,556,366 |
| Placement | 10,297,533,596 | 4,354,521,476 | 4,015,029,628 |

## Reader and semantic verification

The [native audit](../../tests/teacher_audit.cpp) links an isolated [reference bridge](../../tests/egwy_ref.cpp) against the original pinned C++ files. It supplies explicit independent row conversion, checks the upstream filename, slot, raw integer, WDL, distance, and legal-action set against M1. Direct fixtures additionally cover the opening and all initial moves, single/double mills, all protected, asymmetric flying, last placement, a no-target setup, blockade, and material loss with and without reserves. The main sample happened to contain no blocked roots. The named blockade fixture is therefore important.

| Unique canonical families | Placement | Slide | Fly | All | W / D / L |
|---|---:|---:|---:|---:|---|
| Upstream differential | 240,815 | 71,399 | 12,226 | 324,440 | 128,891 / 111,226 / 84,323 |
| Complete-child checks | 127,513 | 12,642 | 2,107 | 142,262 | 58,439 / 43,612 / 40,211 |

- **Reader comparison** used MT19937-64 seed 20261230 and sampled every sector. 1,000 uniform legal games under the M1 human profile yielded 74,881 plies, 72,069 distinct literal keys in stored sectors and 70,959 unique families. The audit recorded complete replay witnesses in `diff.bin.witness.bin` as little-endian move words with 65535 delimiters and verified every replay and membership independently in Python. Its SHA-256 is in the verification record. A further 253,481 families came from artificial inverse slots and random orientations. Use sector plus canonical slot for family identity. The comparison covered 168,408 Black turns, 27,950 final placements and 2,753 decisive positions at least 50 plies from termination. Zero mismatches. Native portion 41.506 s, peak 75,661,312 bytes.
- **Equivalence** checks were additional. Every sixteenth selected family exercised all nonidentity maps that change the board. Every movement family also used the other physical color. All 303,475 geometric and 83,625 color comparisons passed. Repeated images are allowed in those counts. The 324,440 total excludes those comparisons.
- **Bellman** used seed 20261231. In each sector sample up to 300 synthetic families and add its scanned maximum-value slot if distinct. All 546 sectors had complete child coverage. 433 extra maximum targets were new. Among 142,262 unique roots, 61,553 allowed a capture, 8,254 had one WDL maximum, 1,662 had at least 40 choices, 1,370 had DTM ≥50, and 14,749 were at the final placement. Checked all **2,575,568 actions** for perspective, WDL maximum, distance, strict winning progress, longest resistance and drawing witnesses. Zero inconsistencies. Native portion 67.904 s, peak 50,810,880 bytes. The sample shares 17,317 families with the differential run. After excluding overlaps and 3–3, **124,646** additional roots remain. These counts do not include the separate [exhaustive sector audit](THREE_VS_THREE_VERIFICATION.md).
- **Sampling limits.** The comparison quota is 550 synthetic families per sector in addition to witnesses. Both samplers use a bounded candidate budget of min(slots, 5 × quota), with consecutive addresses in small sectors. In larger sectors random slot candidates can overrepresent orbits with aliases before deduplication. No natural-play probabilities or independent-error confidence bounds follow from these samples.

A [long-distance regression](../../tests/long_distance.py) starts at `941200/42c0a0/22/w` in sector 2256, slot 40,939,335, the sole physical maximum value. A minimum-word tie break among distance-optimal actions supplied one reproducible path. At each step both engines agreed on legal actions, graph WDL alternated, and DTM fell by one until a material loss at ply 206. The longest quiet stretch was 181. Applying the provisional clock would have stopped this line at ply 54. This is a setup witness for the difference between objectives. It does not determine the minimax value of that match history.

The first coverage export stopped on a missing Python `Path` import after the comparisons completed. Restoring it and rerunning the export produced all sector receipts. No unresolved mismatch or omitted successor sector remains. Structural completeness and the original reader's agreement qualify egwy7 for **local exact graph labels**. They cannot rule out a common rules or upstream solution error elsewhere. Local draw recurrences by themselves cannot certify a global fixed point or the behavior of a player in cycles.
