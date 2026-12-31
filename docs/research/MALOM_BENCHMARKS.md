# M2B reader economics

> The M2B report, live fixtures and individual verification records are local only. See the [publication review](../LICENSING.md) for the scope of the public evidence.

30 December 2026 · [Native workload](../../benchmarks/malom.cpp) · [Driver](../../scripts/malom_measure.py)

Ryzen 7 8845HS, NVMe system drive, Windows x64, MSVC 19.51 Release /O2, single thread. Some closed sectors use transparent XPRESS16K. No GPU. Seed 226201 reproduces the [M2A generator](../../benchmarks/teacher.cpp) for 8,192 randomized orientations from 12 movement and placement sectors, plus randomized 9–9. These are inverse-slot workloads including aliases. Repeats use the same positions. Windows caching, power and other activity were uncontrolled. First pass means fresh reader, not cold storage.

## Result at 32 MiB and 16 sector handles

Medians of three timed passes except first pass. Latencies are per call including the whole batch. Additional timings and all raw rates are in the receipts.

| Operation | Throughput/s | p50 / p95 µs |
|---|---:|---:|
| Canonical mover normalization, 256 | 11,216,600 | 19.4 / 31.4 |
| First-slot calculation, 256 | 4,376,810 | 63.5 / 69.2 |
| Mixed first pass | 52,375 | 17.9 / 34.5 |
| Mixed repeats | 57,718 | 18.8 / 37.8 |
| Repeated 32 mixed positions | 4,444,470 | 0.2 / 0.3 |
| Repeated 32 from one sector | 5,537,610 | 0.1 / 0.2 |
| Random 9–9 | 56,842 | 17.7 / 493.6 |
| Complete rankings, 512 roots | 5,637 | 87.6 / 659.8 |
| 9–9 inverse and probe, 4,096 | 5,303,140 physical | 749 / 871 |

The first 1,048,576 sequential slots yielded 1,006,831 unique records per pass by checking redirects, about **5.09M unique pairs/s**. This measures a narrow contiguous prefix with no label sink. The mixed repeat range was 57,607–57,921/s. Rankings ranged 3,809–6,773/s. Relative to the historical [M2A sample](TABLEBASE_BENCHMARKS.md), that is about **5.5×** mixed singles and **4.9×** complete roots. M2A's 10.93M indices/s and 8.41M warm singles/s exceed this reader. M2A's 6.94–9.09M unique windows/s also exceed this local prefix. The two window populations differ. M2A reset caches in several workloads, and its download was active. These are workload comparisons, not a controlled claim of universal speed.

## Locality, memory and storage

| Batch | Input/s | Sector/s | Page/s |
|---|---:|---:|---:|
| 32 | 73,057 | 71,472 | 60,324 |
| 256 | 70,704 | 69,683 | 61,831 |
| 1,024 | 76,346 | 78,483 | 70,296 |
| 8,192 | 70,414 | 81,768 | 84,970 |

Page sorting computes indices twice. Its overhead hurts smaller batches. At page budgets of 1, 8, 32 and 64 MiB respectively mixed repeats produced 59,937, 55,483, 57,718 and 98,042/s. Peak working sets were 7.32, 14.30, 39.87 and 70.27 MiB, excluding OS cache, Python and the reference. The 32 MiB run included more workloads. The constructor default stays 8 MiB for conservative interactive use. Use 32–64 MiB for grouped extraction after a resource check.

Initial reader setup took 56.6 ms including orbit construction. The original eight-handle cap thrashed on the 12-sector workload, reopening 79,874 files over 196,608 hot mixed probes versus zero after the change. Cycling first records through 12 files with the original cap took 262.3 µs median per open and probe. Keeping 16 handles gave 0.2 µs for the now-resident cycle. The pilot recorded 1,743 first-pass mixed singles/s, 8,792 repeats/s and 2,024 rankings/s. Its checksum matches the final build. OS warming confounds the before/after rates. For much larger working sets expect reopening and random I/O to matter again. Group roots by material and page.

Buffered 256 MiB reads measured 994 MiB/s median. Three synchronous 1 GiB reads from 9–9 with 4 MiB aligned requests and [Windows file buffering disabled](https://learn.microsoft.com/en-us/windows/win32/fileio/file-buffering) measured 3,951–4,085 MiB/s (median 4,036). Device caching remains possible. This is a separate sequential I/O measurement. It does not predict small random probes.

Hot Python 3-vs-3, five passes over every 23rd slot, measured 681k scalar/s and 318k batch-of-one/s. Input-order batches of 32, 256, 1,024 and 8,192 yielded 2.39M, 2.88M, 2.68M and 2.62M/s. This includes ctypes key packing and output buffer allocation. It excludes dictionaries, Python iteration over each returned value and label writes.

## Conditional estimates

Linear projection, native seconds rounded. No bulk dataset was generated. The corpus must support the assumed locality, and permissions remain a separate gate.

| Target | 1M | 10M | 100M |
|---|---:|---:|---:|
| Unique sequential prefix rate | 0.20 s | 1.96 s | 19.6 s |
| Page-sorted positions | 11.8 s | 118 s | 19.6 min |
| Mixed repeated singles | 17.3 s | 173 s | 28.9 min |
| Complete rankings | 2.96 min | 29.6 min | outside requested budget |

At the measured ranking extremes 10M roots span 24.6–43.8 min. Full installation randomness, start-of-run cache misses and many source switches could cost much more. Include position generation, deduplication, legality and history tags, sorting across workers, split assignment, class reweighting, target packing, output I/O, checksums, model input creation and device transfer in a later pilot.

Use contiguous windows for value pretraining only if permitted. Interleave material strata and independently witnessed play to correct sample bias. For full actions deduplicate child families within blocks and restore original orientation, mover and victim codes. Retain all optimal sets. Teacher-guided trajectories emphasize plausible choices but undersample errors. Consider selective hard-root refresh or compact cached tie groups only after measuring reuse, cost, leakage and rights. Avoid a full secondary store.
