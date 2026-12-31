# Malom Standard qualification · 30 December 2026

> The M2B report, live fixtures and individual verification records are local only. See the [publication review](../LICENSING.md) for the scope of the public evidence.

[Reader API](../TABLEBASE_API.md) · [Verification](CROSS_TEACHER_VERIFICATION.md) · [Benchmarks](MALOM_BENCHMARKS.md)

## Identity and chain of custody

The [authors](https://www.inf.u-szeged.hu/~danner/mills/) offer the Standard Ultra-Strong database via [this torrent](https://www.inf.u-szeged.hu/~danner/mills/dl.php?file=Malom_Standard_Ultra-strong_1.1.0.torrent). No verified direct archive URL appeared in the official page or [repository](https://github.com/ggevay/malom), and no web seed was present. A current reader replacing the pinned comparison path was not established. The GUI download is separate. No alternate database or mirror was used.

| Evidence | Observed value |
|---|---|
| Distribution | Malom_Standard_Ultra-strong_1.1.0, NFO release 2018-03-29 |
| HTTPS metainfo | 119,643 bytes, SHA-256 `47f63ab6b5a61a932fdcc2b61de5e471aa8ab089a7534f141e27950928d59455` |
| v1 info hash | `fcfd8fb86b4e8d18fe700676049f7662b0258cfd` |
| Four files in piece order | Std_DD_89adjusted.7z 12,461,234,879 bytes, Readme.txt 4,335, Release Notes.txt 2,015, Malom.nfo 11,799 |
| Local archive SHA-256 | `8a5776f9352f45bdf31621dcb6608645f87d51ed0283fbb852e94f9eb1bdc408` |
| [Key download](https://www.inf.u-szeged.hu/~danner/mills/dl.php?file=secval.7z) | 14,418 bytes, SHA-256 `3aa8c588f61803ce0fcb98c65a2fd0292c0cbae3e08d9c450b41e695436a8da4` |
| Adjusted key | `std - 89 adjusted.secval` and bundled `std.secval` identical, 7,051 bytes, SHA-256 `5078bf84505fe2845a4af7c36907efa2d66b2eb76f149ce12faa248117405b68` |
| [Source pin](https://github.com/ggevay/malom/tree/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f) | `b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f`. Repository describes 1.1.2, VS2017, versus released VS2013 1.1.0. Matching format and sampled behavior establish scoped interoperability. |
| Source ZIP SHA-256 | `4a4c510bd4b36b53c67a42143ebe917d46f2a49857a1e1bac81e9ccd26e07249` |

Rechecked the M0 pins before transfer. One isolated [libtorrent 2.0.11](https://pypi.org/project/libtorrent/2.0.11/) session at a time, only this hash, external explicit sparse destination, local discovery and port mapping disabled, read-only DHT, 40 connections maximum, 1 MiB/s upload limit. The transfer completed despite tracker errors. No persistent service. Stopped the handle on completion, removed it from the session and ended the process. Re-read all **5,942** [v1 pieces](https://www.bittorrent.org/beps/bep_0003.html) independently, 2,097,152 bytes per full piece including the cross-file tail. SHA-256 values are local observations. No independent publisher signature or archive SHA-256 was located.

The acquisition ran 15:27:04–16:58:06 UTC including interruptions. The first 30-minute bound saved 1,889 pieces. A transient memory stop during recheck led to bounded file I/O and smaller checking queues. Another low-RAM stop prompted a bounded pause and recovery loop. Last per-session samples sum to 12,460,345,781 bytes received and 13,004,893 sent, including protocol overhead. Payload counters show 12,450,455,398 down and zero uploaded in those snapshots. These are lower bounds from sampled torrent counters. The interrupted session's final seconds are unmeasured, and other network traffic such as discovery is outside these counters. Verified payload size is **12,461,253,028 bytes**. Do not equate transport counters with unique bytes or claim no network uploads.

## Storage and integrity

The 508 listed items comprise one directory, 498 sectors, one key, four small ancillary texts/statistics and four binaries. Archive logical total 83,585,163,764 bytes. Inspected paths, attributes, flags, types, sizes, CRCs, solid blocks and methods before extraction. Only exact data names matched by the verified key enter the allowlist. The inner readme matches the verified outer one, _Readme.txt points to it and the enclosed license is GPLv3. No bundled executable or DLL was run. Data extraction includes all sectors and their key. Archive retained. [Capacity and incident record](../HARDWARE_AND_STORAGE.md).

The final pass recomputed every CRC and local SHA-256. All sizes matched the zero-overflow prediction. This validation covers the installed data. Excluded binaries have transport verification only. The reader assumes immutable files between validation and use. Detecting arbitrary value substitutions that still parse requires rechecking hashes. Use a fresh handle after any change.

## Native layout

For a validated completed position put the mover in the low 24 bits, the opponent in the next 24, and reorder both hands. M1 and Malom use identical point numbers. MTB1 uses [row order](EGWY7_QUALIFICATION.md) and a different canonicalizer. Malom filenames encode W, B, WF, BF in that order. In `std_W_B_WF_BF.sec2` the 64-byte header is little-endian 32-bit 2, 3, 12, one zero flag byte and zero fill. At offset 64+3i a packed little-endian word holds two signed 12-bit fields. High −2048 means substitute the true high value from the footer. The footer follows all slots, with a 32-bit count and signed 32-bit (slot, value) pairs. The reader validates size, uniqueness, sentinel and bounds, imposing an explicit 65,536 exception cap per open file. Every installed footer has zero entries. [Original I/O](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/sector.cpp).

[Original hash](https://github.com/ggevay/malom/blob/b1a619ceefe5aac1e5f488a8e2a1f98c7079c56f/Malom_megoldas/hash.cpp#L42-L154). Enumerate least mover masks numerically at fixed popcount. Let f be the zero-based orbit ordinal. For tied maps retain the inverse of the **last** forward operation taking the minimum to the input. Malom forward IDs 0–15 correspond to M1 IDs `1,2,3,6,4,5,7,8,9,10,11,14,12,13,15,0`. Transform both masks. Delete occupied mover bits and rank the remaining opponent positions p₁<…<p_B, zero-based, by sum C(pᵢ,i) for i starting at one. First slot is f × C(24−W,B) + rank. Quotient and remainder invert it. For aliases apply operation −d−1 to the transformed board, preserving the mover and reducing the other mask to its stabilizer minimum, then rank again. Never chase a second tag. [Values and tie handling](MALOM_VALUE_SEMANTICS.md).

## Reference build and limitations

The original GUI includes C++/CLI and VB.NET. Its API returns one selected move. The [private build generator](../../scripts/malom_reference.py) uses verified source, no solution retargeting or program installation. It compiles actual upstream hash, inverse, key loader, file reader, tags, corrections and symmetry tables with WRAPPER mode. It exposes the first index, removes managed debug output, declares inv extern, fixes array deletes and converts the GUI value type to native C++ with pointer syntax and equivalent signed integer comparisons. [Reference driver](../../tests/malom_ref.cpp) groups requests by sector and keeps one large hash alive. The [VB driver](../../tests/malom_driver.vb) compiles the original Standard geometry, mill test and PerfectPlayer move generation with a minimal state carrier. Neither executable links M1. The separately authored reader stores small sorted orbit lists and computes opponent ranks directly. Its 16-file cap and fixed page budget avoid the original eight large hash objects.

The comparison exercises source behavior, including the native ignore-DD switch. It does not assert binary identity to 1.1.0, test DLL loading, or emulate Combined/random selection. It shares the file format and upstream rules assumptions. See [cross-checks](CROSS_TEACHER_VERIFICATION.md).

## Reproduction and continuation

[Normal commands](../TABLEBASE_API.md#m2b--standard-ultra-strong-research-binding). For a clean rebuild, use CPython 3.12 x64 and a VS x64 toolchain with the .NET Framework v4 compiler. Use the existing verified archive if present. No transfer is needed here. A fresh swarm session requires a fresh scope check. Download the [official 7-Zip Extra 26.07](https://github.com/ip7z/7zip/releases/tag/26.07) into ignored scratch as `extra.7z`. Compare its published release digest before using Windows tar to extract only `x64/7za.exe` and License.txt. The installer checks the executable digest. The wheel lock is specific to CPython 3.12 Windows x64.

```powershell
$py = "$HOME\miniconda3\python.exe"
& $py -B scripts\malom_acquire.py prepare
# Only with renewed transfer scope and an incomplete archive
& $py -m pip install --isolated --only-binary=:all: --no-deps --require-hashes --target build/m2b/client -r configs/malom-client.txt
& $py -B scripts\malom_acquire.py transfer --minutes 150
# Repeat transfer for recheck and resume only if incomplete
& $py -B scripts\malom_install.py inspect
# For an authorized installation with sufficient measured capacity
& $py -B scripts\malom_install.py install
& $py -B scripts\malom_install.py validate
```

Inspect before installation and examine any divergence from the recorded inventory. Use a plain destination with room for all missing logical bytes plus at least 53 GiB free before starting. The half-second extraction guard includes a 2 GiB cushion over the 50 GiB floor. Do not rely on inherited compression for new files. The recovery command `scripts\malom_install.py normalize` changes only the installation's allocation. Use on interrupted installations with double reservations after checking scratch. It releases inherited NTFS compression and can apply XPRESS16K to closed files with CRC checks. Resume validates complete files, replays a short prefix before appending and stops on mismatches. A full-size but invalid preallocation requires separate inspection and explicit handling before resume. Never truncate a verified sector or the archive. No approval to repeat the transfer follows from these instructions.
