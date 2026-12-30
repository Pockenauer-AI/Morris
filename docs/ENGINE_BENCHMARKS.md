# Engine benchmark baseline

**29 December 2026 · Windows x64 · single thread.** These measurements describe a local Release build on a Ryzen 7 8845HS laptop (8 cores, 16 logical processors, 16 GiB, Windows 11 Home build 26300). No GPU work, core pinning or fixed clock. See [M1 report](milestones/M1_REPORT.md) for the source revision, memory and storage.

## Reproduction

Run in PowerShell from the project root. [build.cmd](../scripts/build.cmd) locates the Visual Studio Build Tools installation. [run.py](../benchmarks/run.py) checks each fixture's action and depth-three totals, prints median, minimum and maximum rates per second and writes all seven rates to the ignored `build/Release/engine-bench.json`. A rerun replaces that local file.

```powershell
.\scripts\build.cmd
& "$HOME\miniconda3\python.exe" -B benchmarks\run.py
```

- VS 2026 Build Tools 18.7.3, MSVC 19.51.36248 x64, CMake 4.3.1-msvc1, Ninja 1.13.2, CPython 3.12.5. Standard libraries and OS APIs only. C++ flags from Ninja were `/DWIN32 /D_WINDOWS /EHsc /O2 /Ob2 /DNDEBUG -std:c++20 -MD /W4 /permissive- /utf-8 /EHsc /constexpr:steps1000000`. No link-time optimization.
- [Native harness](../benchmarks/engine.cpp) prepares all 16 orientations and cycles through 256 preselected actions where applicable. Each task doubles from 16 iterations to a warm-up batch of at least 25 ms or 2²⁶ iterations. Seven measured batches use the selected size with `steady_clock`. The checksum consumes outputs. Timing excludes parsing, transport and output formatting. Non-inlined microbenchmark calls, result reads and checksum accumulation are included.
- Generation fills a reusable fixed array at a validated root. Both transition benchmarks read the child key. Copy-make copies the small position and calls make once. In-place make/unmake includes a second call to restore. Canonicalization finds a fixed-color minimum over the geometric group. Pack + hash computes the full key and mixes it for bucket selection. These tasks exclude history and heap allocation.
- Perft uses [graph rules](PERFT_RESULTS.md) at depth three. It constructs a fresh Match with initial vector allocation per root, counts frontier events directly without materializing the last child, and uses no per-node allocation, history updates or cache. Rates count target-depth paths only. A search including evaluation, transpositions and move ordering would do different work.
- Python `timeit` measures the [reference](../tests/reference.py) generating and allocating complete move lists in one fixed orientation, with cyclic GC disabled during timing. Same warm-up threshold and seven repeats. No native bridge. This comparison illustrates the cost of the readable oracle. The workloads and allocation policies differ.

## Positions

The [six fixtures](../tests/perft.json) use White to move. Only the empty board is included as a witnessed opening. Others are synthetic setups for specific operations. Capture counts include every victim choice at the root.

| ID | Position | Board W/B | Root turns | Captures | Depth-three paths |
|---|---|---:|---:|---:|---:|
| early | `000000/000000/99/w` | 0/0 | 24 | 0 | 12,144 |
| late | `25840b/c821b0/11/w` | 8/8 | 15 | 8 | 2,732 |
| dense | `25940b/ca21b0/00/w` | 9/9 | 33 | 27 | 3,005 |
| sparse | `800016/10a100/00/w` | 4/4 | 11 | 4 | 1,688 |
| fly | `800006/10a000/00/w` | 3/3 | 56 | 3 | 155,350 |
| heavy | `c600c6/10ba11/11/w` | 8/8 | 22 | 21 | 2,913 |

## Rates

Median (minimum–maximum). Native columns use **millions per second**. Python uses **thousands per second**. Generation counts whole lists. One make/unmake pair counts once.

| ID | C++ lists M/s | Python lists k/s | Make/unmake M/s | Copy-make M/s |
|---|---:|---:|---:|---:|
| early | 15.81 (12.50–16.03) | 33.78 (33.39–33.89) | 171.87 (169.02–173.86) | 167.72 (163.19–175.84) |
| late | 22.12 (21.85–22.37) | 49.22 (49.01–52.24) | 156.19 (122.74–158.55) | 148.43 (130.15–150.32) |
| dense | 8.55 (7.97–8.72) | 25.91 (25.33–26.37) | 146.22 (134.20–151.69) | 138.27 (123.92–142.36) |
| sparse | 18.18 (16.37–18.45) | 38.62 (36.76–38.69) | 155.24 (152.74–157.51) | 152.16 (149.91–153.60) |
| fly | 6.28 (4.86–6.41) | 13.83 (12.66–14.05) | 158.72 (125.64–160.85) | 174.72 (173.81–181.07) |
| heavy | 13.54 (11.50–13.79) | 35.88 (34.80–37.74) | 137.28 (122.11–142.01) | 134.18 (117.00–139.41) |

| ID | Canonical M/s | Pack + hash M/s | Perft leaves M/s |
|---|---:|---:|---:|
| early | 20.27 (19.00–24.79) | 351.56 (345.02–356.32) | 60.80 (59.09–62.23) |
| late | 33.29 (26.91–34.42) | 341.24 (321.94–352.98) | 46.10 (43.14–47.00) |
| dense | 23.93 (19.11–35.85) | 351.71 (284.98–360.28) | 43.52 (38.96–44.55) |
| sparse | 34.96 (33.70–35.49) | 352.85 (345.69–358.11) | 46.50 (45.01–47.66) |
| fly | 34.21 (30.95–34.41) | 340.99 (284.59–343.62) | 60.73 (58.34–67.64) |
| heavy | 33.30 (32.85–33.94) | 345.94 (291.10–359.54) | 43.28 (34.59–44.88) |

## Interpretation

The slowest list rate occurred with 56 flying actions. Dense movement also has many victim choices. Those are priorities for profiling if future search spends most of its time generating lists. Canonicalization costs more than packing and mixing a single position. Its value will depend on the reuse gained. On this run in-place transitions had a higher median on five fixtures and copying led on flying. Several ranges overlap. The call counts differ and a previous development run favored copying on four fixtures. Retain both methods until measured in a real caller.

The final build's median perft range was 43.28–60.80 million leaves/s. A prior build before direct symmetry input checks gave 34.78–59.63 million on the same fixtures. This variation cautions against attributing speed differences to a code change from a single laptop session. The seven-batch ranges describe within-run spread only.

Windows reported a peak working set of **4,231,168 bytes** for the native benchmark process, including executable, runtime and allocator. This excludes Python and the compiler. Release object sizes in bytes were Position 12, Move 2, Undo 2, Moves 652 and Match 48 plus its vector allocation. The raw timing file was 8,784 bytes. The checksum `bd6445ee5cffcf92` depends on adaptive batch sizes. It keeps results observable and is unsuitable as a correctness fingerprint.

### Run identity

The uncommitted source snapshot is identified by SHA-256 `d10d31a455498fcc4732c23301f2380a50a471bd88b465fe145b17a2f20ddda3`. To reproduce it, take the 20 build and code files listed in [the report](milestones/M1_REPORT.md#16-files-created-or-modified), excluding documentation. Sort repository-relative forward-slash paths by code point. For each file write its raw-byte lowercase SHA-256, two spaces, path and LF. Hash the resulting UTF-8 bytes. Line-ending changes affect this fingerprint.

| Measured local artifact | SHA-256 |
|---|---|
| `morris.exe` | `3004dbb12d6b9c412d8c8a0062cdb5def0fb7049014e668b5d8b0795376d9547` |
| `morris_api.dll` | `70fb4259c11c7b3126751a605cfc6262dd08bb4e888c90bb6c0e1d47539189a6` |
| `engine_bench.exe` | `a7f41014d07361e103a09741259b1d0c1826f1bed66dd09a5b4c7c392999ba8f` |
| `engine-bench.json` | `d1c7fe3bfd59f25ac8b9fa5a7ac3614688c73774c6f283f81962c370ec2bb4eb` |

Build metadata and runtime measurements can change on subsequent runs. There are no package lockfiles, models, training splits, opponents or external data used in this measurement.
