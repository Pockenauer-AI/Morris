# M0 report • Nine Men's Morris

29 December 2026 · Local Windows investigation · **Foundation delivered, teacher qualification still open**

## 1. Executive summary

**Malom Standard Ultra-Strong is the best candidate found for learning distinctions between draws.** The smaller egwy7 tables are the better starting point for inexpensive WDL and distance checks. Full Malom use looks realistic with one installation, more available RAM and bounded streaming. The main risks are data rights, actual peer availability and untested archive/reader compatibility. No conclusion about a final optimal model size is justified yet.

The authorized M0 research and repository work stops here. The teacher cannot be signed off as verified. No M1 implementation, full download, training, site, external communication or publishing was performed.

## 2. Verified scientific findings

[Gasser](https://library.slmath.org/books/Book29/files/gasser.pdf) established the initial draw using movement retrograde analysis and 18-ply opening search. [Gévay & Danner](https://arxiv.org/pdf/1408.0032) cover placement and distinguish draws. M0 independently reproduced **26,761,357,420** symmetry orbits in the alternative's material envelope, including **8,904,593,601** in movement. This is neither an exact reachable count nor a count of complete histories. See the [literature and counting audit](../research/LITERATURE_REVIEW.md).

## 3. Perfect versus Ultra-Strong

A start strategy protects the opening result. A strong strategy realizes the value after arbitrary reachable mistakes, including progress toward forced wins. Ultra-Strong play prioritizes harder draws for fallible opponents. In [Table IX](https://arxiv.org/pdf/1408.0032#page=10) the statistics-based approach won 25% against the authors' largest tested alpha-beta budget, compared with 12% for strong play. The stone-difference approach won 32% there. These are author results against a particular opponent. No universal best draw policy follows.

## 4. Available tablebases

| Candidate | Coverage / size | Confidence |
|---|---|---|
| [Malom](https://www.inf.u-szeged.hu/~danner/mills/) | Full standard game, draw classes, ~11.61 GiB torrent, ~78 GiB installed | Official metadata, key and source inspected. Main archive untested. |
| [egwy7](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables) | Both phases, WDL and decisive distance, 546 individual files totaling 8.71 GiB | File manifest summed. In-memory checks of 58-byte opening and 49,525-byte 3–3 files matched Git IDs and decoded as expected. Remaining contents unverified. |
| [eigenraum](https://github.com/eigenraum/solving-nine-mens-morris/blob/c5190edd1d75ba9d481ef86f21979c859667d9d2/README.md) | Reported ~17 GB movement data plus opening search and experimental ML | Source and results reviewed. No approved comparable Ultra-Strong download established. |

## 5. Teacher choice

Use the adjusted standard release if rights, integrity, local cost and parity pass. Begin comparison with egwy7 on 3–3, then expand by verified sectors and placement boundaries. WDL alone cannot reproduce Malom draw preferences. Keep separate teacher IDs. A failure to qualify Malom need not prevent classical and WDL research.

## 6. Format and integration

The [source and byte audit](../research/TABLEBASE_ANALYSIS.md) supports mover-relative masks, four material counts, two-stage symmetry indexing, 64-byte headers, three-byte relative entries, redirects and overflow storage. Decode with the matching sector key. Generate complete actions and compare transformed successor pairs to reconstruct all ties. Distinguish decisive distance from draw preferences.

**Must everything be extracted?** For arbitrary coverage budget a full installation. A targeted probe may need just the key and relevant sectors. The official torrent exposes one 7z archive. Neither efficient selective extraction nor direct in-archive lookup is verified. The stock reader expects unpacked files.

**Can training avoid a huge secondary dataset?** Yes by design. Batch probes by sector and offset, stream bounded samples, cache by material, and store seeds and small manifests. Label throughput remains unmeasured.

## 7. Licensing findings

[Program licensing](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/License%20%28gpl-3.0%29.txt) is GPLv3 with some v3-or-later headers. No unambiguous grant was verified for Malom data mining, bulk labels, trained weights or redistribution. Egwy7 marks the dataset MIT and separately licenses code MIT. Confirm attribution and release scope. Eigenraum rights remain unresolved. Keep the upstream research tool separate. See [rights review](../LICENSING.md).

## 8. Rule compatibility

Adopt the [specified board and complete turns](../GAME_RULES.md), flying at three, one removal even on double closure, and the all-protected exception. Position-only data cannot decide arbitrary repetition or quiet-ply histories. The Malom GUI and experiments use 50 quiet plies. A separate threefold/50 match proposal needs confirmation. Test threshold precedence and artificial zero-victim setups explicitly.

## 9. Actual hardware

Windows 11 Home, Ryzen 7 8845HS (8 cores/16 threads), RTX 3050 Laptop 6 GiB, 16 GiB physical RAM and one 953.87 GiB NVMe SSD. C free ranged from 139.44 to 146.31 GiB. Free RAM was initially 336–388 MiB and later 1.21 GiB. A local PyTorch 2.5.1+cu121 CUDA availability check passed. MSVC is present. Legacy build support and torrent tooling are unconfirmed. [Inventory](../HARDWARE_AND_STORAGE.md).

## 10. Peak disk and feasibility

**Conditionally feasible.** Plan 91.61–94.61 GiB for download and direct extraction. A combined small research workflow estimates 103.71 GiB and leaves ~35.73 GiB at the lower disk sample. Duplicate full extraction would exceed space. Recheck space and seek at least 4 GiB available RAM for early tests. Estimates include proposed allowances, not measured archive scratch or training peaks.

## 11. Technical architecture

Prefer an independent portable rules core, a research-only batch worker, isolated Python sampling and evaluation, and later a self-contained client. Validate against native reference behavior before optimizing mapped reads or introducing bindings. See [boundaries](../ARCHITECTURE.md).

## 12. Most promising research

Start with symmetry-aware alpha-beta and small exact flying sectors. Compare a compact quantized policy/value or incremental evaluator plus search with the classical player at equal bytes and latency. Supervise tied safe actions, decisive progress and draw rank separately. For **mathematical guarantees**, investigate lossless blocks, verified decision diagrams, exact exception lists, bound-certified search and strategy-only subgraphs closed under all opponent replies. Require progress and independent certificates.

[Prior work](../research/EXISTING_APPROACHES.md) includes opening bounds, packed databases, symbolic-player imitation, RL designs and partial neural value compression. M0 found a reversed blunder comparison in the reviewed neural evaluation. A useful contribution is a leakage-controlled, full-phase comparison of practical win rates, exact harm and total client cost with independent metric controls. [Research plan](../research/RESEARCH_STRATEGY.md).

## 13. Evaluation methodology

Group all color-normalized symmetry equivalents before splitting. Freeze witnessed, stratified and adversarial pools, reserve opponent families, swap seats and bootstrap opening clusters. Report WDL, action sets, unique saves, conversion, defense and practical wins alongside serialized and total bytes, RAM, p95 latency, nodes/s and browser performance. Publish non-dominated points and uncertainty. Finite tests cannot establish perfection. [Benchmark protocol](../research/BENCHMARK_DESIGN.md).

## 14. Files and directories

[README](../../README.md), [AGENTS](../../AGENTS.md), [.gitignore](../../.gitignore), [path defaults](../../configs/paths.toml), [counting check](../../scripts/count_positions.py), this report and the linked rules, architecture, licensing, hardware, roadmap, five research documents and [decision log](../decisions/DECISION_LOG.md) form the foundation.

Local Git on `main` has no remote. Reserved `engine/`, `tablebase/`, `agents/`, `training/`, `benchmarks/`, `experiments/`, `models/`, `website/` and `tests/` with placeholders. Added `scripts/`, `configs/` and `docs/{research,decisions,milestones}/`. Created empty sibling `Morris_Data/{downloads,tablebases,datasets,checkpoints,experiment_artifacts}/`. The sandbox created owner-mismatched empty Git metadata. It was preserved in the M0 temporary folder and Git reinitialized under the workspace owner. No global trust exception was added.

**Validation record.** Checked all 26 project files against the expected inventory. Resolved 71 internal references including section anchors and matched 39 distinct pinned GitHub file paths to the inspected archives. Verified the coordinate translation against the independent board definition for all 16 mills and 32 edges. Re-ran the arithmetic script and checked its slot estimate against the 498-row key. Verified 28 Git exclusion examples, visibility of the intended files, five empty external folders and no remote. These are foundation checks. External URLs can change, and no engine tests were run.

## 15. Milestone sequence

[Detailed gates](../ROADMAP.md) cover M1 rules, M2 teacher, M3 references, M4 data and benchmarks, M5 search, M6 supervised learning, M7 policy/value and draw preferences, M8 hybrid search, M9 compression, M10 proofs, M11 exploitation, M12 adversarial evaluation, M13 website, M14 client optimization and M15 reproducibility/release. Scope remains provisional.

## 16. Risks and incomplete checks

The web viewer could not retrieve several raw files and the torrent directly. Bounded HTTPS reads recovered the primary source archives, torrent metadata and separate keys. GNU pages were unavailable through the viewer, so the bundled GPL text and a license mirror were used. A university article page failed, with related methods checked in the author's dissertation. Initial sandbox inventory failures were recovered with scoped reads.

No tracker test, archive directory, publisher archive checksum, extraction measurement, compiled Malom probe, complete independent solve or full paired benchmark. Exact reachable totals, GUI/solver corner-case parity, unrestricted use rights and real query throughput remain open. Source-derived findings are not payload validation.

## 17. Owner decisions

No M0 decision is pending for documenting this foundation. Before acquisition choose whether to authorize a large download, peer transfer including possible uploads, extraction and any missing tools. Authorize outreach separately if desired. Set the human-match draw default before freezing comparative games. Decide distribution rights, project license, remote and publication separately before release.

## 18. Next steps, subject to new prompts

**M1** should implement and independently test geometry, atomic turns, history profiles, path counts, symmetries and undo without a teacher dependency. **M2** should resolve rights and delivery, confirm resources and the key/header pair, run small cross-reader fixtures and only then consider full coverage and throughput tests. Stop at M0 for this request.
