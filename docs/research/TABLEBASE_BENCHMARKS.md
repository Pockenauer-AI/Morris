# Local tablebase benchmarks

**29 December 2026 · Single-thread Windows x64 Release.** [Machine-readable measurements](m2a/benchmarks.json) · [Usage](../TABLEBASE_API.md#verification-and-measurement)

## Workloads

- AMD Ryzen 7 8845HS, 16 GiB physical, Samsung NVMe system drive, Windows 11 Home build 26300. MSVC 19.51.36248, C++20 with `/O2 /Ob2 /DNDEBUG -MD /W4 /utf-8 /permissive- /EHsc /constexpr:steps10000000`, CMake 4.3.1-msvc1, Ninja 1.13.2, Zstandard 1.5.7 and CPython 3.12.5. One reader and one worker per measurement. No GPU or fixed frequency.
- [Native harness](../../benchmarks/teacher.cpp) uses MT19937-64 seed 226201. It draws 8,192 fixed mixed queries uniformly over 12 sector IDs (33, 34, 44, 57, 67, 78, 89, 99, 1023, 1056, 1078, 1089), then uniformly over physical slots, then applies a random geometry. These are synthetic inputs. A second sequence uses only 9–9. Generation is outside timing. The relevant files had passed transport checks. The remaining sector download was running during these tests.
- Index tables were primed while building inputs. Mixed first pass used an empty application cache once. The repeated series normally have five runs, resetting page and file caches between repetitions. No attempt to clear OS caches. The single warm workload primes 32 mixed roots and cycles through them 65,536 times per run. Canonical and full-index loops use 512 calls of 256 positions each, following a warm-up over the mixed inputs. Canonical timing includes conversion to row order. Index includes canonicalization.
- Timers include the lookup, allocation where applicable, checksum, loop and clock overhead. Individual operation latencies use a steady clock, so sub-microsecond values have limited resolution. Throughput is the median run rate. Ranges give minimum–maximum. p50 and p95 in microseconds refer to a **timed call**, including all positions in a batch. For five observations p95 is the maximum. Process peaks are Windows peak working set and exclude OS file cache, compiler, Python and the other processes.

## 32 MiB page cache

| Task | Units/s | Range | p50 µs | p95 µs | Page hits |
|---|---:|---:|---:|---:|---:|
| First pass, mixed | 4,293 | 4,293–4,293 | 126.5 | 669.7 | 30.5% |
| Teacher canonical masks | 64,816,500 | 39,234,900–65,038,500 | 4 | 7 | — |
| Full slot index | 10,927,500 | 10,514,800–10,967,000 | 23.2 | 24.2 | — |
| Warm single | 8,411,760 | 8,296,220–8,455,490 | 0.1 | 0.1 | 100.0% |
| Random 9–9 | 8,626 | 5,947–8,978 | 117.4 | 196.9 | 7.2% |
| All actions, roots | 1,139 | 580–1,684 | 507.9 | 3,608.7 | 82.2% |
| Sequential physical slots | 48,677,500 | 40,284,700–49,351,700 | 73.4 | 198.5 | 100.0% |
| Stream and decompress, bytes | 549,317,000 | 546,052,000–597,456,000 | 755,145 | 759,661 | — |
| Random mixed | 10,462 | 9,163–13,702 | 105.5 | 206.1 | 30.5% |

Action throughput is measured in root positions, 512 full legal lists per run. It includes root lookup, M1 generation, successor evaluation, terminal treatment and tie classification. Sequential physical reads visit the first 4,194,304 physical 9–9 slots in chunks of 4,096. Streaming visits the entire 9–9 file three times, one call per pass. That row counts decompressed bytes including reads and frame validation. The raw-slot and byte rows exclude inverse mapping and alias filtering.

### Batches

Each run consumes the same mixed set of 8,192 M1 keys. Native batch work includes validation, decoding the keys, location, ordering, page lookup, scattering and a check of every result. The input, sector and block orders refer to the order in which the reader actually fetches values.

| Order / batch | Positions/s | Range | p50 µs | p95 µs | Page hits |
|---|---:|---:|---:|---:|---:|
| input / 1 | 12,955 | 10,844–13,879 | 98.7 | 170.1 | 30.5% |
| input / 32 | 13,783 | 12,555–14,304 | 2,288.8 | 3,105.6 | 30.5% |
| sector / 32 | 14,082 | 13,926–14,404 | 2,239.1 | 2,804.7 | 30.4% |
| block / 32 | 14,055 | 14,037–14,430 | 2,241.8 | 2,849.6 | 30.4% |
| input / 256 | 14,273 | 13,935–14,379 | 17,689.7 | 21,342.5 | 30.5% |
| sector / 256 | 14,512 | 14,093–14,567 | 17,559 | 20,339.7 | 30.1% |
| block / 256 | 14,221 | 13,059–14,739 | 17,652.4 | 22,377.9 | 30.1% |
| input / 1,024 | 8,364 | 7,845–12,278 | 119,414 | 140,419 | 30.5% |
| sector / 1,024 | 8,397 | 7,652–8,843 | 119,950 | 140,687 | 27.6% |
| block / 1,024 | 7,974 | 7,170–9,142 | 125,502 | 150,212 | 27.6% |
| input / 8,192 | 7,907 | 7,130–8,281 | 1,036,000 | 1,148,920 | 30.5% |
| sector / 8,192 | 9,209 | 9,072–9,238 | 889,596 | 902,955 | 38.1% |
| block / 8,192 | 8,874 | 8,670–9,106 | 923,189 | 944,865 | 38.2% |

### Cache budget

Each budget starts a fresh process. MiB here is a bound on decoded page payload. File headers, input arrays, sort scratch and bookkeeping are additional. Up to 16 handles remain open. No larger cache is proposed.

| MiB | Mixed single/s | p50 / p95 µs | Hits | Block batch 8,192/s | Batch hits | Peak MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 8 | 6,960 | 161.2 / 285 | 22.9% | 9,694 | 38.2% | 14.29 |
| 32 | 10,462 | 105.5 / 206.1 | 30.5% | 8,874 | 38.2% | 39.37 |
| 64 | 8,341 | 150.1 / 257.9 | 33.6% | 8,666 | 38.2% | 70.70 |
| 128 | 6,825 | 171.9 / 311 | 36.1% | 7,203 | 38.2% | 135.19 |
| 256 | 6,070 | 184.9 / 360.3 | 38.0% | 11,005 | 38.2% | 263.61 |

More cache improved hit counts for scattered singles, with little benefit for a single globally sorted batch that touches each page together. Differences in frequency, OS caching, related disk traffic and test order limit throughput comparisons. Keep the 32 MiB default. Re-evaluate budget with future sampling traces. There is no consistent winner among batch orders at all sizes.

## Python boundary

[Bridge harness](../../benchmarks/bridge.py) times a hot 3–3 working set, using 8,192 precomputed keys from every 23rd physical slot. The native call reuses input and output buffers. The Python wrapper validates integers, allocates ctypes arrays and returns rows without dictionary conversion. Input order is used. Each measurement has a direct warm-up and five runs of max(3, floor(8,192 / batch)) calls. The empty call measures Python/ctypes dispatch and native empty-batch processing in calls/s. Other rows use positions/s.

| Binding / batch | Rate | Range | p50 µs | p95 µs | Page hits |
|---|---:|---:|---:|---:|---:|
| abi / 0 | 567,785 | 558,457–600,719 | 1.5 | 1.7 | — |
| abi / 1 | 574,152 | 487,573–674,006 | 1.6 | 2 | — |
| python / 1 | 295,003 | 265,457–342,706 | 3.3 | 3.8 | — |
| abi / 32 | 6,414,031 | 6,130,819–7,596,439 | 4.6 | 5 | — |
| python / 32 | 2,085,380 | 2,023,116–2,270,384 | 14.8 | 16 | — |
| abi / 256 | 10,266,951 | 9,846,154–10,469,010 | 24.9 | 25.8 | — |
| python / 256 | 2,583,086 | 2,518,213–2,645,568 | 97.8 | 109.4 | — |
| abi / 1,024 | 10,288,872 | 10,168,818–10,838,846 | 97.15 | 105.4 | — |
| python / 1,024 | 2,587,901 | 2,456,445–4,007,828 | 385 | 514.1 | — |
| abi / 8,192 | 11,140,021 | 11,119,356–12,533,021 | 733.1 | 741.1 | — |
| python / 8,192 | 2,554,306 | 2,546,498–3,330,713 | 3,178 | 3,346 | — |

## Streaming unique labels

The [window benchmark](../../benchmarks/windows.cpp) samples 64 disjoint windows, one per equal-size physical stratum per sector (MT19937-64, seed 73091). A warm-up pass precedes five native-cache-reset runs. Invert the physical address, reindex, discard aliases, query retained values and accumulate key and value in a checksum. The count is accepted pairs per run. Input sampling, output writes, feature construction and training are excluded. Latency is per window.

| Sector | Slots/window | Accepted | Pairs/s | Range | p50 / p95 µs |
|---|---:|---:|---:|---:|---:|
| 33 | 3,283 | 169,604 | 6,944,470 | 6,568,450–7,417,110 | 367.7 / 519.4 |
| 44 | 16,384 | 932,320 | 9,093,100 | 8,312,940–9,696,400 | 1,541.8 / 2,021.7 |
| 99 | 16,384 | 1,046,194 | 7,887,240 | 6,156,510–8,368,040 | 2,048.4 / 3,256.7 |
| 1089 | 16,384 | 1,027,025 | 7,443,030 | 7,163,210–7,631,870 | 2,136.5 / 2,426.5 |

### Estimated generation time

Linear extrapolations assume these medians persist and include only the measured work. Repeating an 8,192-query pool can make a long run look faster than a new, widely scattered workload. Real runs add sampling, mixing, labeling logic and I/O.

| Workload | Items/s | 1 million | 10 million | 100 million |
|---|---:|---:|---:|---:|
| Mixed random single | 10,462 | 1.59 min | 15.93 min | 2.66 h |
| Mixed block-sorted 8,192 | 8,874 | 1.88 min | 18.78 min | 3.13 h |
| 9–9 unique windows | 7,887,240 | 0.13 s | 1.27 s | 12.68 s |
| Full action sets | 1,139 | 14.63 min | 2.44 h | 24.38 h |

For value-only research, use stratified contiguous windows, reject alias slots, keep split families together and shuffle within bounded buffers. For externally supplied positions, group requests by sector and block when batches have locality. Complete action targets need many more probes. Measure child deduplication and scatter across roots during the future pipeline milestone before budgeting a full corpus. None of the estimates represents a generated dataset.

## Bounded sampling pilot

[Sampler](../../benchmarks/sampling.py) · [machine results](m2a/verification.json). CPython seed 72719. The first three rows draw with replacement. The class-uniform row rejects aliases and then samples with replacement. The scan visits each canonical slot once. The last two select ongoing turns from 128 M1-profile games per policy and use all phases. Values are from the position-only teacher. Batches stream in windows of 1,024 and only the first 256 distinct families per row receive complete action diagnostics. “One best” counts unique WDL maxima in those 256, with ordering bias.

| Distribution | Observations | Distinct families | Win / draw / loss | DTM ≥20 | One best |
|---|---:|---:|---|---:|---:|
| Uniform ordered triples 3–3 | 4,096 | 4,057 | 3,395 / 5 / 696 | 104 | 1 |
| Uniform physical slots 3–3 | 4,096 | 4,046 | 3,380 / 6 / 710 | 117 | 1 |
| Uniform classes 3–3 | 4,096 | 4,044 | 3,367 / 9 / 720 | 120 | 1 |
| Complete unique scan 3–3 | 169,626 | 169,626 | 140,621 / 269 / 28,736 | 4,892 | 10 |
| Uniform complete turns | 9,290 | 8,886 | 3,164 / 4,424 / 1,702 | 1,385 | 29 |
| Prefer captures when possible | 5,338 | 4,935 | 1,342 / 3,399 / 597 | 950 | 35 |

A target of 16 distinct families per class reached only 5, 6 and 9 per class in the three small 3–3 samples because draws are scarce. Targeted stratification can address scarcity, with weights retained for evaluation. Uniform physical arrangements include artificial setups. A uniform distribution over **reachable** positions has not been constructed. Uniform legal turns favor certain histories, and a capture preference changes duration and sector mix (134 vs 184 sectors here). Neither is a calibrated model of human play. No training corpus was written.
