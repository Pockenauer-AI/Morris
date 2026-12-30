# Teacher audit • 2026-12-29

**M2A update.** [egwy7 qualification](EGWY7_QUALIFICATION.md) supersedes the M0 two-file status below. Its [independent 3-vs-3 audit](THREE_VS_THREE_VERIFICATION.md) and [benchmarks](TABLEBASE_BENCHMARKS.md) apply only to egwy7. The following Malom evidence remains a source audit. See the [separate M2B plan](MALOM_INTEGRATION_PLAN.md).

**Recommendation.** Prefer Malom Standard Ultra-Strong for graded draws, subject to data rights and parity. Use egwy7 first for a cheap independent WDL/distance check. Keep provenance separate. [Rights](../LICENSING.md), [capacity](../HARDWARE_AND_STORAGE.md) and [rules](../GAME_RULES.md) are independent acceptance gates.

## What was actually available

| Evidence | Direct findings | Limit |
|---|---|---|
| [Malom authors](https://www.inf.u-szeged.hu/~danner/mills/) and [standard torrent](https://www.inf.u-szeged.hu/~danner/mills/dl.php?file=Malom_Standard_Ultra-strong_1.1.0.torrent) | Standard **1.1.0**. Site advertises 12 GB compressed and 78 GB uncompressed. [Standard readme](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/Readme_std.txt) says 77.8 GB. | Website and small metadata accessible via HTTPS. No tracker contact, peer test, archive download or installation. Historical seedbox statement does not establish current availability. |
| [Malom source](https://github.com/ggevay/malom/tree/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f) | Inspected pinned source and [separate key archive](https://www.inf.u-szeged.hu/~danner/mills/dl.php?file=secval.7z). Standard draw-distinguishing build, no stone-difference flag. | Later source tree may differ from bundled 1.1.0. No compiled reader or binary compatibility test. |
| [egwy7 manifest](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables/tree/a08e2ecd05590ffaf6c045efcac3c5b06b914e10) and [solver](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/README.md) | 546 independently addressable packed files, 9,347,097,191 bytes. Two tiny files verified below. | WDL and distance only. Full correctness is an author claim. |
| [eigenraum](https://github.com/eigenraum/solving-nine-mens-morris/blob/c5190edd1d75ba9d481ef86f21979c859667d9d2/README.md) | Rust solver, movement results, opening search and neural experiments. | No matched, rights-cleared Ultra-Strong data identified. [Further comparison](EXISTING_APPROACHES.md). |

Choose **Standard** rather than Morabaraba FBD, Lasker or extended starting material. The separate Malom GUI ZIP is not a tablebase. The official page offers torrents for Ultra-Strong and describes obtaining extended data by contacting the authors.

### Packaging and integrity

The torrent was read as metadata, never opened in a client. Its four file lengths sum to **12,461,253,028 bytes**.

| Torrent member | Bytes |
|---|---:|
| `Std_DD_89adjusted.7z` | 12,461,234,879 |
| `Readme.txt` | 4,335 |
| `Release Notes.txt` | 2,015 |
| `Malom.nfo` | 11,799 |

The 119,643-byte metainfo contains 5,942 SHA-1 piece hashes (118,840 bytes), 2,097,152 bytes per full piece. M0 locally calculated these identifiers using standard library hashes. [BEP 3](https://www.bittorrent.org/beps/bep_0003.html) explains piece integrity and info hashes.

| Object | Local identifier |
|---|---|
| Torrent SHA-256 | `47f63ab6b5a61a932fdcc2b61de5e471aa8ab089a7534f141e27950928d59455` |
| v1 info hash | `fcfd8fb86b4e8d18fe700676049f7662b0258cfd` |
| Separate 14,418-byte secval.7z SHA-256 | `3aa8c588f61803ce0fcb98c65a2fd0292c0cbae3e08d9c450b41e695436a8da4` |
| Raw 7,051-byte `std - 89 adjusted.secval` SHA-256 | `5078bf84505fe2845a4af7c36907efa2d66b2eb76f149ce12faa248117405b68` |

These identify observations, not publisher signatures. No independent publisher digest for the big archive was found. After authorization re-fetch metadata, compare, verify every piece, record local archive SHA-256, list members and test archive integrity. Validate paths and sizes before extraction. Hash sectors as installed. Read all bundled terms first. Peer transfer can upload data and expose network information. Seek explicit permission for that mode or obtain another authorized transfer.

**Partial use.** The torrent exposes one archive, no separately selectable sectors. [7z supports solid blocks](https://www.7-zip.org/7z.html). Without the directory and block map we cannot establish member boundaries, solid grouping or selective extraction cost. A named member may require decoding preceding data. Do not promise bandwidth savings. No verified archive random-access reader was found. The stock code opens real sector files, seeks to a footer and individual records. It cannot probe this 7z directly.

The [GUI discovers present sectors](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/PerfectPlayer.vb#L30-L56). With the matching global key, a single unpacked sector may suffice for a stored position value. For all-action ranking require parent context and **every nonterminal child** sector, with virtual losses for terminal material. Example 3–3 flying stays 3–3 or wins by capture. 4–3 needs 3–4 after a quiet move, while 3–4 can also reach 3–3 after a capture. Full arbitrary standard coverage should budget the entire installed set. Verify partial operation in M2. Solver recomputation has larger dependencies than reading.

## How to index a position

Source-derived expectations below use the pinned tree, awaiting actual sector bytes.

1. Accept completed turns. [PerfectPlayer.Eval](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/PerfectPlayer.vb#L546-L570) packs two 24-bit masks, swapping colors and counts for Black to move. Low 24 bits are the mover and high 24 the opponent. Use [Malom point order](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/MalomAPI/Bitboard.png). A sector `std_W_B_WF_BF.sec2` uses mover and opponent on-board counts followed by their **remaining** reserves. The root is 0,0,9,9. Movement and flying have both reserves zero. The [adjusted key](https://www.inf.u-szeged.hu/~danner/mills/dl.php?file=secval.7z) has 498 rows, including 49 such movement sectors. It is not a verified archive listing.
2. [Hash construction and lookup](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/hash.cpp#L42-L154) number mover-mask orbits in increasing fixed-popcount order. Transform the **whole** board using a mover canonicalizer. Delete mover-occupied positions from the opponent bit string. Rank this B-subset of 24−W free points in increasing bit-pattern order. Slot = mover orbit ID × C(24−W,B) + opponent rank. First-mask stabilizers leave duplicates. A symmetry tag can require one further transformation and recomputation. Use original transform IDs/order. Test round trips against the native reference and skip alias slots in sequential sampling.
3. [Build constants](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/common.h#L38-L116), [header size](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/sector.h#L70-L76) and [sector I/O](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/sector.cpp#L71-L108) imply a 64-byte header. Expect three Windows little-endian 32-bit integers (version 2, stride 3, second-field offset 12), then flag byte 0, then padding. Reject mismatches. Other variants/legacy `.sec` differ.
4. At 64 + 3×slot read a little-endian 24-bit word. Sign-extend both 12-bit halves. High field −2048 escapes to a trailing map. At 64 + 3×slot_count read a 32-bit entry count then index and true second field as pairs of 32-bit integers. Check length, bounds, uniqueness and sentinel resolution. See [extraction](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/sector.cpp#L255-L314) and [footer loading](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/sector.cpp#L419-L434).
5. [Tagged values](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/eval_elem.cpp#L103-L128) use relative first key r and second field d. If r≠0, this is a value. If r=0 and d<0 after overflow handling, follow symmetry −d−1. If r=0 and d≥0 it is a count-state, tied to the current sector rank. That count is neither a distance nor the number of optimal moves. Fail on unresolved redirects, malformed records or missing files.

## Values and actions

[Study IV-A/B](https://arxiv.org/pdf/1408.0032#page=6) and [key loader](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/sec_val.cpp#L34-L84) explain the distinction between absolute and relative evaluation. Let S be the signed rank of the current sector. For a resolved entry the absolute first key is **A = S + r**. For the inspected adjusted key only, virtual extrema are −299 (loss) and +299 (win). Every intermediate rank is a theoretical draw, including negative ranks. A=0 is the equal-material stable class (NTESC), different from r=0. For example, a count-state in 8–9 with S=−59 is a disadvantageous draw. An 8–9 state need not remain in that class. Never infer WDL from the sign of a raw field.

**Where ranks come from.** Let T=W+D+L denote sector statistics under strong play. A transient sector scores (W+D/2)/T. For a paired non-transient sector combine own wins with opposite-sector losses and half the draws from both, divided by both totals. Order, center and enforce opposite signs for paired sectors, including zero for self-pairs. The authors manually lowered 8–9. The small archive has both original and adjusted keys. The latter gives 8–9 = −59, 9–8 = +59, 6–3 = +112. Use the key paired with the specific solution. Do not substitute rederived ranks or mix keys. A draw value describes the stable class under optimal continuation for this ordering. It is ordinal, with no calibrated win probability.

**Distance.** For decisive outcomes use plies until termination, minimized by the winning player and maximized by the losing player. A completed capture belongs to the same ply. For draws the second key encodes relative time preferences along an optimal path to the first count-state or terminal. Contributions from sectors on opposite sides of the target can cancel. Propagation adjusts signs when the relative comparison reverses and loses distance information at equality. Never train this as literal plies to draw. Preserve raw fields and expose a distinct optional draw tie key.

**Reconstructing action sets.** The table stores values per position. Expand legal complete turns, including each victim, via independent rules. For each child compute WDL from its mover's perspective and negate once. Maintain three outputs even when equal.

| Target | Definition |
|---|---|
| WDL-optimal set | All actions maximizing parent WDL. Every action can tie in a forced loss. |
| Decisive progress set | Restrict winning choices to shortest wins, forced losses to longest resistance, keep draws tied. |
| Ultra-Strong ordering | Rank every action by the native parent-relative comparison below. Keep all equal maxima and ordered tie groups. |

For a child (r,d) with sector C and parent sector S, let q=r+C+S. The [correction function](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/eval_elem.cpp#L155-L169) and [wrapper](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Wrappers/wrappers.h#L121-L196) give the parent pair **(−q, 1 + sign(q·r)·d)** for a normal full turn (sign(0)=0). Compare larger first key first. On equal positive first key prefer smaller second, equal negative prefer larger, zero ignores second. This minimizes distance for a forced win and delays forced loss. A terminal material win has parent pair (virtual_win−S,1). A blocked child is a loss at distance 0. Check the [verifier](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/verify.cpp#L59-L94). Pending capture has special wrapper logic and should stay outside this formula.

Store action tuples in original orientation, absolute WDL, decisive distance or null, draw rank when applicable and tie groups. Reject incomplete child sets. Check max child backs up to the parent and Ultra-Strong maxima lie in the WDL set. [GoodMoves](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/PerfectPlayer.vb#L316-L350) collects ties and [ToMove](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/PerfectPlayer.vb#L415-L435) chooses randomly. A single observed move cannot supervise uniqueness. Counting opponent replies is an optional additional heuristic.

## Integration experiment for M2

- **Correctness first.** [MalomAPI](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/MalomAPI/Readme.txt) is a static 64-bit, non-thread-safe VB.NET interface over Wrappers.dll. It expects files in the working directory and returns a random optimal move as changed bits. It offers no documented bulk all-label interface. Use it as a membership check. For parity expose all values in a separately built research-only reference harness via the existing C++/CLI and VB paths. Avoid loading arbitrary bundled executables. Check toolset, .NET targeting packs and permissions first.
- **Transport.** Prefer a long-lived local CLI worker with a framed binary batch protocol over spawning a process per state. One serial worker initially. Compare original C++ lookup (highest fidelity), an independently implemented read-only mapped reader (less copying, harder parity), then an optional native Python binding only if IPC dominates. Do not link the public client or independent engine to the GPL reference. [Architecture](../ARCHITECTURE.md).
- **Locality.** The [wrapper](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Wrappers/wrappers.cpp#L37-L70) caches eight hashes. Three fixed arrays in [hash.h](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/hash.h#L31-L54) alone require (4+1+2)×2²⁴ = 112 MiB per object, plus 4×2^(24−W) bytes for the opponent lookup, inverse arrays and exceptions. API estimates 1–2 GB. Start with one active sector or a bounded two-sector custom cache, share tables by material when verified, and bound resident pages. Mapping 78 GiB of files does not remove page faults. Before relying on eviction, review [array allocation and destruction](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/hash.cpp#L86-L133). The inspected code pairs array allocations with scalar delete in the destructor. Stress-test an isolated build with memory diagnostics. No crash was observed or tested here.
- **Sampling.** For scans, invert slots, discard aliases, filter and tag reachability, compute split IDs before augmentation and shuffle within bounded windows. Random sampling should draw canonical orbits with documented weights. Stratify by phase, material and outcome. For action labels group deduplicated child requests by sector and offset then restore order. Avoid a CSV/JSON mirror.
- **Unmeasured sizing hypotheses.** Assuming 50–500 μs per serial cold random lookup gives 2k–20k values/s. Assuming 1–10 μs per warm native lookup gives 100k–1M/s. At 20 uncached children per root, divide by at least 20 for all-action labels. Streaming at an assumed 100 MiB/s would move ~35M raw triples/s before indexing and decoding. These are arithmetic scenarios, not measurements. Measure cold/warm, sequential/uniform/stratified, value vs action, batches 1/64/1024/8192, cache misses, RSS, page faults and p50/p95 before selecting a backend.

## Alternative feasibility test

The [HF API listing](https://huggingface.co/api/datasets/egwy7/nine-mens-morris-tables/tree/main?recursive=true&limit=1000) at revision `a08e2ecd05590ffaf6c045efcac3c5b06b914e10` contained 49 moving files (2,983,494,615 bytes) and 497 placing files (6,363,602,576 bytes). Largest 277,664,630 bytes. 245 entries exposed LFS digests. Others include Git blob IDs. Pin a revision, verify whichever applies, and keep local SHA-256. No unpacked mirror required.

[MTB1 layout](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/pack/include/morris/packed.hpp#L19-L60) and [reader](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/pack/packed.cpp#L115-L165) use magic, little-endian block width, slot/block/overflow counts, offsets and optional overflow arrays. Independent Zstandard frames cover 65,536 slots each, with four cached blocks in the reader. [Value](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/value.hpp) 0 means draw. Otherwise subtract 1, odd plies mean win and even loss. Use [row-wise coordinates](https://github.com/egwy7/nine-mens-morris-solved/blob/686fb579e9c190c313750b965b65f486e3c94047/core/include/morris/board.hpp#L9-L37). Map an egwy7 index to Malom using this array in egwy7 order.

    1 2 3  9 10 11  17 18 19  0 8 16  20 12 4  23 22 21  15 14 13  7 6 5

M0 fetched only two tiny samples into memory via HTTPS, matched size and Git blob ID, parsed headers and offsets and decoded all frames. Reproduce from the [pinned tree](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables/tree/a08e2ecd05590ffaf6c045efcac3c5b06b914e10) with an existing Zstandard decoder. No files retained in the repository.

| Sample | Observation | SHA-256 |
|---|---|---|
| `placing_9_9_0_0.mtb` | 58 bytes, one slot, one frame, decoded 0 (draw) | `fe407dad186a0077f6e227ca0bc0d28a8def04c236adcb5e9898ed25a45dd904` |
| `moving_3_3.mtb` | 49,525 bytes, four frames, 210,140 slots, max byte 27 (26 plies) | `1e900efc98f031efe7a6c7819adcb7629dd0262cd8409ed84d8b3b0aa755057d` |

Both overflow counts were zero. This corroborates framing and two useful invariants. It does not check the other 544 files, successor consistency or parity with Malom. Egwy7 supplies no original draw ranking. Reconstructing that ordering from WDL alone needs an additional global retrograde calculation with chosen ranks. Local reply statistics are a different target.
