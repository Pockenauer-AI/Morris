# Windows feasibility audit

> The M2B report, live fixtures and individual verification records are local only. See the [publication review](LICENSING.md) for the scope of the public evidence.

**Local readings, 2026-12-29, Vienna time.** GiB and MiB are binary. Figures can change during the day. No stress test, tool installation, process shutdown or cleanup was performed. A later owner-shell check at 15:51:58 showed 1.21 GiB available RAM and 146.31 GiB free on C. Python resolved in that shell. Retain the lower free-space reading for planning.

## Inventory

| Item | Observed |
|---|---|
| OS and CPU | Windows 11 Home 10.0.26300, AMD Ryzen 7 8845HS with Radeon 780M, 8 cores / 16 threads |
| Discrete graphics | NVIDIA GeForce RTX 3050 6GB Laptop GPU, WDDM driver 572.83, compute capability 8.6. 6,144 MiB VRAM, 5,705 MiB free in one snapshot. |
| CUDA | Driver reports CUDA 12.8 support. Toolkit `nvcc` 12.5.40 on PATH. Existing Conda `cuda` Python 3.12.7 imported PyTorch 2.5.1+cu121, reported runtime 12.1 and `torch.cuda.is_available() == True`. No kernels, training or throughput tests. |
| System memory | 4 × 4 GiB physical capacity, 15.31 GiB OS visible (16,053,108 KiB). FreePhysicalMemory 397,544 KiB at 15:37, 344,216 at 15:42, 354,560 at 15:44. **Only 336–388 MiB available** during these samples. |
| Disk | One integrated Samsung MZVL21T0HCLR-00BL2 NVMe SSD, GPT, 1,024,209,543,168 bytes (953.87 GiB). No second mounted data drive observed. |
| Partitions | Disk 0 partition 1 System 260 MiB, 2 Reserved 16 MiB, 3 Basic C 1,021,821,583,360 bytes, 4 Recovery 2,000 MiB. Only C has a drive letter. |
| C volume | NTFS 951.65 GiB usable total. Free 152,270,381,056 bytes (141.81 GiB) at 15:37, 149,718,712,320 (139.44 GiB) at 15:42. Use the lower sample to plan. Sibling data is on this same disk. |
| Python tooling | Neither `python` nor `py` resolved in the initial sandbox shell. Miniconda base Python 3.12.5 x64, Conda 25.11.1, uv 0.11.2. Offline uv also located 3.12.10 and 3.12.13. Avoid relying on aliases or unrelated caches. |
| Existing environments | Base plus 12 Python-bearing subenvironments found under the standard Miniconda installation, including 3.11 and 3.12. Base metadata lists torch 2.3.1. Some environments have cu126 builds. Only the dedicated `cuda` environment was import-tested. Keep future project packages isolated. |
| Native tools | Visual Studio 2022 Community 17.12.3 and 2026 Build Tools 18.7.3. x64 MSVC toolsets 14.42, 14.44 and 14.51 found by path, bundled CMake present. No cl, gcc, g++, clang, clang++, MSBuild or CMake resolved directly on PATH. Use a developer shell. .NET Framework Release registry value 534296. C++/CLI component query gave no confirming instance. Actual legacy target packs and Malom build remain untested. |
| Other tools | Git 2.56.1.windows.2, Node v24.12.0, npm command available. No Node packages required. |
| Archives | Windows bsdtar 3.8.9 with libarchive and liblzma, PowerShell Expand-Archive. Successfully listed the tiny official 7z and read selected text members to stdout with tar. No dedicated 7-Zip, WinRAR or PeaZip detected. Main archive support untested. |
| BitTorrent | No qBittorrent, Transmission CLI, aria2c or Deluge detected in command, common installation or registered application checks. Cannot exclude portable tools. No client started. |

**Method.** Read selected CIM properties for processor, video, memory and OS, Windows Storage inventory, `nvidia-smi`, `nvcc --version`, command discovery, VS installer inventory and package metadata. Sandbox CIM and network calls initially failed. Scoped read-only checks outside it succeeded. These are point samples, not a continuous usage trace. Recheck using `Get-Volume -DriveLetter C`, `Get-CimInstance Win32_OperatingSystem | Select-Object FreePhysicalMemory` and `nvidia-smi` immediately before heavy work.

## Storage model

[Packaging and layout evidence](research/TABLEBASE_ANALYSIS.md) · [Count reproduction](research/LITERATURE_REVIEW.md#what-is-being-counted) · [Malom requirements](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom3/Readme_std.txt).

The [official page](https://www.inf.u-szeged.hu/~danner/mills/) says 78 GB uncompressed. The key and format imply **83,582,099,742 bytes (77.842 GiB)** before exceptions and extras if all 498 rows have sectors. Calculation is 27,860,688,626 slots × 3 + 498 × (64 header + 4 exception count). Add 8 bytes per exception, program files, metadata and allocation overhead. This supports interpreting the advertised figure conservatively as GiB. Exact expanded bytes and scratch needs are still unknown.

| Scenario | Additional SSD use from a clean start | Basis |
|---|---:|---|
| Full download, verified size | 11.61 GiB | All four torrent members once |
| Full direct extraction with archive | **91.61–94.61 GiB planned** | 11.61 + 78 installed + 2–5 scratch. Assumed one output tree, no staging copy. Leaves ~44.83 GiB at high estimate. |
| Accidental second full output tree | ~172.61 GiB | Adds 78 GiB to high case. Does not fit. Avoid drag-and-drop via a temporary staging area and cross-volume copy. |
| Malom subset if selectable | 11.61 + selected output + 2–5 GiB | 3–3 projected 630,488 bytes before exceptions. Largest single sector ~1.69 GiB. A 2 GiB selection budgets 18.61 GiB. The full archive is still assumed. |
| Alternative packed files | 2.78 GiB movement, 8.71 GiB all | Direct independent files. Allow one extra largest file (~0.26 GiB) for atomic verify/rename. A duplicate download cache could double usage. |
| Streaming | 0 persistent examples, 0.25 GiB optional rolling spool | Proposed bounded queues in RAM. IDs, plans and small logs separately. |
| Limited sample | ~61 MiB per million at 64 bytes, ~0.60 GiB for 10 million | Example fixed-width value record budget. With 10 million × 256-byte average all-action rows, ~2.38 GiB. Cap by bytes, measure real distribution. |
| Checkpoints and runs | 2 GiB proposed envelope | Example 1M trainable floats × 16 bytes with Adam state and extra copy × 5 snapshots ≈76 MiB, plus exports, reports, traces. Larger runs require a new estimate. |
| Tooling and eventual web build | 6 GiB provisional environment, 0.25 GiB web staging | Example 25 MiB whole client × three copies ≈75 MiB, remainder for maps and overhead. No release size target. Count build caches separately if larger. |

**Combined example** with full Malom, small pipeline and no duplicate backup is 94.61 + 0.25 + 0.60 + 2 + 6 + 0.25 = **103.71 GiB**, leaving ~35.73 GiB. Adding the entire packed alternative plus 0.26 staging raises that to ~112.68 GiB and leaves ~26.76 GiB. A single 64-byte row for every 26.76 billion orbits would cost about 1.56 TiB. Do not materialize that copy.

## Operating recommendation

1. M1 needs no teacher. Start M2 with a few packed comparison files. If moving to Malom, seek approval for the specific acquisition mode and storage. Confirm activity, archive requirements and rights independently.
2. Use a provisional **30 GiB free-space reserve** for Windows, pagefile growth and ordinary work. For the direct full workflow require current free space above projected peak plus reserve (about 134 GiB for the combined example). List real member sizes and update estimates before writing. Stage directly to the intended volume. Do not run both full installations by default. Never automatically delete the archive, caches or prior checkpoints.
3. At the observed free RAM, postpone extraction, native lookups and training. Recheck in a quieter session, target at least 4 GiB available for initial one-worker tests, then profile actual peak. The [stock API](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/MalomAPI/Readme.txt) suggests 1–2 GB. Large custom caches and parallel loaders can exhaust that margin. New training should measure host and device peaks separately and start with small batches. 6 GiB VRAM is plausible for small models, no measured training capacity claim.
4. Keep a data manifest and monitor bytes during writes. On predicted reserve breach, stop safely with a resumable partial file. This is feasible on this SSD **conditionally**, without recomputing the solution.

## M2A actual use • 29 December 2026

The original observations above describe M0. The M2A commission required a **50 GiB free-space floor**. The pre-transfer reading was 170.77 GiB free disk and 2,252 MiB available RAM. The configured external root resolved to sibling `Morris_Data` with no pre-existing table files. Rechecking the M1 source and the same installed MSVC x64 compiler, CPython 3.12.5 and Zstandard 1.5.7 development files avoided new toolchain or package installation.

- 546 MTB1 files occupy **9,347,097,191 logical bytes** (8.71 GiB), plus 135,573 bytes of external per-file and gate receipts at validation. Logical totals exclude NTFS allocation overhead. After the full download a fresh rehash began at 160.53 GiB free and 4,579 MiB available RAM. The difference between disk readings includes other system activity.
- The [downloader](../scripts/egwy.py) allows at most four concurrent HTTPS transfers. Incomplete files consume part of the final budget and are renamed in place. The largest single file is 277,664,630 bytes. Below a 1 GiB scratch allowance plus the floor and remaining file requirement, a transfer is refused. No second compressed mirror or raw expansion was created.
- Native verification uses serial workers. Earlier 3–3 runs with less than 4 GiB available used the reduced quotient, with a pre-run estimate of 128 MiB. The final independent run began with 4,372 MiB available and used about 56 MiB peak. The full structural scan used 7,450,624 bytes peak. Cache benchmarks ranged from 14.29 to 263.61 MiB process peak. See [measurements](research/TABLEBASE_BENCHMARKS.md) and [solver details](research/THREE_VS_THREE_VERIFICATION.md).
- With egwy7 retained, revisit the Malom estimate from the *current* free space. Do not subtract egwy7 twice or assume scratch, memory or storage permissions carry forward.

## M2B actual use · 30 December 2026

Rechecked AMD Ryzen 7 8845HS, RTX 3050 6 GB Laptop GPU (6,144 MiB), Windows-accessible physical memory 15,676 MiB on the 16 GiB laptop. Initial available memory 1,113 MiB and SSD free **139.85 GiB**, below the M2A snapshot. No GPU work. Acquisition and validation used local CPU and the existing NVMe. Receipts give timed snapshots. Free RAM fluctuated enough to interrupt a torrent recheck. The final client used ordinary bounded reads, a 128-block checking queue and pauses at 320 MiB available.

| Artifact | Logical bytes | Storage |
|---|---:|---|
| Preserved egwy7 | 9,347,097,191 | Unchanged sibling data |
| Standard transfer | 12,461,253,028 | Archive and three small support files retained |
| Standard data and adjusted key | 83,582,106,793 | 67,444,410,913 allocated bytes reported by Windows, including 20 compressed sectors |

Archive inventory lists the exact 508 members. The data-only installation is 77.84 GiB logical and about 62.81 GiB allocated. A plain full install from scratch with archive, 50 GiB floor and 3 GiB cushion needs about 142.45 GiB free before acquisition. The archive had no extra overflow payload. Only sector files and the key were extracted. The decoder uses one thread, up to 64 MiB dictionary in the observed LZMA2 blocks, no second installation and small streaming buffers. No uncompressed staging tree.

**Incident and resolution.** The compressed directory initially saved allocated bytes but free space fell approximately by logical size plus allocated size. The guard stopped the child as free space approached 52 GiB. Lowest observed subsequent reading was 54,667,767,808 bytes (50.91 GiB). Sampling cannot certify every instantaneous free-space value. Only the incomplete, preallocated `std_7_9_0_0.sec2`, CRC `22A89D12` versus expected `CBA1B679`, was truncated after checking its zero tail and archive receipt. No completed sector or unrelated file was removed. A volume diagnostic returned Windows access denied. A [similar Windows observation](https://superuser.com/questions/1330063/extracting-or-copying-files-to-a-compressed-ntfs-folder-makes-windows-report-t) suggested a per-file experiment. Removing inherited compression returned space. A closed-file NTFS recompression looked successful until rereading the data again consumed extra free space. Another preflight prevented further extraction.

Switched to a plain directory and [Windows compact](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/compact) XPRESS16K on selected closed files. The first 1,151,798,144-byte trial occupied 395,059,200 bytes and retained SHA-256 after rereading. Free space reached 95,126,372,352 bytes before completing the last 28,223,279,909 logical bytes. All CRCs and the adjusted-key digest passed. Available after full validation was 75.70 GiB SSD and about 3,073 MiB RAM. Recheck before any substantial run. For recovery use the [specific procedure](research/MALOM_QUALIFICATION.md#reproduction-and-continuation).

## M3–M15 campaign · 30 December 2026 UTC

[Resource measurements](research/campaign/resources.json) · [run ledger](../experiments/ledger.py) · [campaign report](milestones/M3_M15_REPORT.md).

At campaign start 74.96 GiB SSD and 3,814 MiB physical RAM were available. Windows reported 15,676 MiB total visible RAM. The RTX 3050 Laptop showed 6,005 MiB free VRAM. All fitting used one-thread NumPy BLAS on the CPU. The selected base Python's PyTorch installation reported no CUDA. We did not change environments, enable cloud compute, download another copy of a teacher or modify the prior archive.

The retained measurements total **15,442.248 process CPU seconds** across 96 counters. Node 13,876.889 s, native 943.594 s, Python 621.765 s. These are disjoint selected process counters, some summed across workers and some sampled shortly before exit. Their sum differs from wall time. It omits uninstrumented pilots, individual tests, compilation, browser and release work. The highest recorded process peak was 938,573,824 B during the level-six native solver. This excludes simultaneous processes. The minimum available memory among the included watcher samples was 1,486 MiB. Other point-in-time checks and instantaneous peaks can differ.

At 23:10 UTC the external campaign directory held 712 files, 893,914,422 B. Selected project scratch held 743,908,499 B including the isolated browser and its archive, build tools, previous public builds, local previews and independent release reconstruction. These trees totaled **1,637,822,921 logical bytes**. The drive had 72.58 GiB free, the lowest included ledger sample, about 2.38 GiB below the launch baseline. A later 23:22 UTC spot check showed 72.45 GiB free. The drive is shared and this delta includes unrelated changes. The 50 GiB floor held at all recorded campaign checks. No system-wide peak or instantaneous guarantee is available.

On one identity run `python -B experiments/ledger.py` after the full study. When project-only and external research scratch use distinct file owners, run `python -B experiments/ledger.py --project-only` under the local build identity and `python -B experiments/ledger.py --with-project` under the research identity. Only counts, sizes and time cross this boundary. Earlier attempts found that the access trials used `rssKiB` for Node's maxRSS, and that each identity could read only one of the two isolated reproduction directories. The corrected census reads the actual counter and combines the separately timestamped totals without changing permissions. Reproducing the census later will measure the current disk state.
