# Local exact teacher · v1

The M2A reader answers one question. With the current mover and reserves, what is the best outcome under [standard graph rules](GAME_RULES.md)? It has no quiet clock, occurrence count, pending removal or strategic draw classes. A playable graph win can still be a drawn match. Use the independent M1 Match first when the question concerns an actual game. Never use a history-free hit to overwrite an adjudicated result.

## Windows quick start

From the repository root, with the M1 tools, Python 3.11+ and the local Zstandard headers, DLL and import library. The default ZSTD_ROOT is `%USERPROFILE%\miniconda3\Library`. Use the same architecture for Python and the DLL. No network request occurs at query time.

```powershell
$py = "$HOME\miniconda3\python.exe"
.\scripts\build.cmd
& $py -B scripts\egwy.py source
.\scripts\build-teacher.cmd
& $py -B scripts\egwy.py path
& $py -B scripts\egwy.py status C
& $py -B tablebase\egwy7.py query
& $py -B tablebase\egwy7.py query --pos 800006/10a000/00/w
& $py -B tablebase\egwy7.py moves --play a7 b6 d7 f6
& $py -B tablebase\egwy7.py raw --sector 33 --slot 68592
```

The separate command uses M1's existing JSON inspector to parse a starting position and optional completed turns. It sends only the resulting turn position to the teacher. This keeps the M1 executable free of Zstandard and tablebase linkage. The CLI reports one JSON object. A failed query exits nonzero. Use the persistent binding below for repeated calls.

### Installation and revalidation

[Acquisition script](../scripts/egwy.py) reads `configs/paths.toml` or absolute `MORRIS_DATA`. Its data root must resolve outside this repository. Inside that root, the default layout is `tablebases/egwy7/<revision>/`. All MTB files are peers so the upstream reader can use them directly. Per-file receipts go under `manifest/`. Never point a reader at files being replaced. Reopen after any repair. Treat an installation as immutable between integrity checks.

Run only for the authorized egwy7 revision and stop on any failed gate. The [pinned inventory](../configs/egwy7.json) already exists. `pin` refreshes the metadata from the exact revision and changes its retrieval timestamp. `source` verifies the pinned upstream ZIP or reuses the verified M0 copy, and writes the small reference sources and license under ignored `build/egwy`.

```powershell
& $py -B scripts\egwy.py fetch A --only moving_3_3 placing_9_9_0_0
& $py -B scripts\egwy.py fetch A
& $py -B scripts\egwy.py qualify A
& $py -B scripts\egwy.py fetch B --jobs 4
& $py -B scripts\egwy.py qualify B
& $py -B scripts\egwy.py fetch C --jobs 4
& $py -B scripts\egwy.py validate C
```

A and B are cumulative. A certificate plus valid predecessor files is required to fetch the next stage. `fetch C` resumes. To narrow it, supply `--only moving_4_5` or another listed sector. The downloader checks the local file size and upstream Git blob ID or LFS SHA-256 before reuse, and records its own SHA-256. A server ignoring Range causes just that partial to restart. Finalization uses a same-directory rename after checks. An invalid existing final file raises an error and stays in place. `status C` lists present and missing files and partial bytes, without claiming verified contents. `validate C` rehashes the inventory and checks header fields. The streaming scan additionally checks all offsets, frames and values.

## Reading from Python

```python
from tablebase.egwy7 import Reader

with Reader(mib=32) as db:
    keys = [0x0099000000000000, 0x000010a000800006]
    rows = db.batch(keys, order="block")
    for row in rows:
        print(row.record())
    print(db.evaluate(keys[1]))
    print(db.raw(33, 68592))
    print(db.stats())
```

- Single query `query(key, mode="graph")` and `batch(keys, order="block")` take unsigned M1 64-bit keys. Order may be `input`, `sector` or `block`. The latter two stably permute requests inside a call and scatter back to caller order. Every row has an independent status. Batch accepts at most 1,048,576 positions. Prefer bounded windows. Keep the ctypes array for bulk work, materializing dictionaries only where needed.
- `raw(sector, slot)` also returns a reconstructed M1 key and canonical slot. Skip an alias if that slot differs from the requested one. The sector ID in decimal is 1000h + 100k + 10a + b, where h,k are remaining mover/opponent reserves and a,b are their on-board counts. Example 33 means moving 3–3 and 1034 means placing with hands 1–0 and board 3–4. A movement inverse picks White to move. Swapping both colors and mover preserves the query in that phase.
- `stats(reset=True)` returns hits, misses, file opens, bytes decompressed, resident pages and handle count, then drops the page and handle caches. The OS file cache remains outside this API. One context is serial. Give each parallel worker a separately budgeted context.
- [Native API](../tablebase/teacher.hpp) separates source identity, graph result, requested mode and diagnostic evaluation. [The implementation](../tablebase/reader.hpp) owns a 1–256 MiB data LRU, default 32, and up to 16 file streams with headers. A block holds at most 65,536 bytes. Tables, buffers for sorting, reader bookkeeping, Zstandard scratch space, the process and OS cache add memory beyond that budget.
- [The C ABI](../tablebase/bridge.cpp) uses an opaque handle, caller-owned fixed-width buffers and versioned exports. Pair open and close. A negative transport return indicates invalid call or internal failure. Never interpret output from a failed call. `mtb_batch_v1` operates on completed graph positions only. `mtb_turns_v1` needs space for 324 actions at most. Windows x64 result stride 32 bytes, turn stride 56. This ABI is in-process. Use the [M1 wire contract](POSITION_ENCODING.md) for storage.

## Values and failure behavior

| Field | Meaning |
|---|---|
| Teacher | `egwy7/MTB1`, pinned revision and `std-graph-v1`. Obtain once per source or read the CLI envelope. |
| `wdl` | +1 win, 0 draw, −1 loss for the current mover. Missing on error. |
| `dtm` | Remaining completed plies under shortest win / longest loss. Zero for a terminal loss. Absent for draws. |
| `raw` | Resolved upstream integer before WDL conversion. Absent for a virtual material loss and rule-derived terminal children. |
| `sector` and `slot` | Physical location after egwy7 ordering and mover normalization. No physical slot for virtual loss. |
| `strategic_rank` | Always absent here. M2B must preserve any applicable sector-relative fields and tie rules separately. |

Native sentinels are −2 for unavailable WDL, −1 for missing raw, sector or DTM, minimum int32 for missing rank and maximum uint64 for missing slot. Check the error first. The Python record converts the sentinel values to nulls. Error codes in order from zero are `ok`, `missing` sector, unsupported `variant`, `unsupported` domain/resource envelope, `invalid` state or slot, incompatible `history`, `corrupt` bytes, `version` mismatch, `io` or allocation failure, `incomplete` action coverage and `inconsistent` backup. Malformed M1 text fails at the inspector. A successful decode alone cannot detect an otherwise well-formed file with altered values. Recheck the manifest for content integrity.

## Complete action values

Generate every M1 action including each victim. A material or blocked child is a loss at zero plies for the new mover, without requiring a lookup. Otherwise query the child. Negate WDL once and add one to a decisive distance. A blocked root can be inspected at its stored slot. A root already below three material is a virtual loss.

An evaluation returns the root and all supported child results. With full coverage the best action value must equal the root. `wdl_optimal` covers every maximum. `distance_optimal` keeps fastest wins or slowest losses among those maxima and retains every drawing maximum. Degradation can be `win_to_draw`, `win_to_loss` or `draw_to_loss`. A slower win or faster loss retains WDL. In a forced loss all legal turns tie on WDL. Missing children or a contradiction suppress **all** optimal flags and harm labels. A failed root returns an error before enumeration. A terminal root has an empty legal list.

## Verification and measurement

```powershell
& $py -B tests\test_teacher.py
& $py -B scripts\m2a.py solve
& $py -B scripts\m2a.py compare
& $py -B scripts\m2a.py scan
& $py -B scripts\m2a.py diff
& $py -B scripts\m2a.py bellman
& $py -B scripts\m2a.py coverage
& $py -B scripts\m2a.py chain
& $py -B scripts\m2a.py benchmark
& $py -B scripts\m2a.py windows
& $py -B scripts\m2a.py sample
```

`verify` runs solve through chain in order. `bellman` consumes the maximum-value slots from `scan` and counts overlap with `diff`. The ignored `build/teacher/results/` directory holds reports, two sorted family lists and the legal replay witnesses. For a subset use `$db = & $py -B scripts\egwy.py path` and `.\build\teacher\teacher_audit.exe $db diff 5000 99`. Replace `diff` by `bellman` for complete child checks when the dependencies are present. See [qualification](research/EGWY7_QUALIFICATION.md), [independent solve](research/THREE_VS_THREE_VERIFICATION.md) and [performance](research/TABLEBASE_BENCHMARKS.md).

## M2B · Standard Ultra-Strong research binding

[Qualification and integrity](research/MALOM_QUALIFICATION.md) · [mathematics](research/MALOM_VALUE_SEMANTICS.md) · [coverage](research/CROSS_TEACHER_VERIFICATION.md). Local Windows x64 only. Use the same MORRIS_DATA resolution as MTB1. Never point the trusted upstream reference at unverified files.

```powershell
$py = "$HOME\miniconda3\python.exe"
& $py -B scripts\malom_acquire.py prepare
.\scripts\build-malom.cmd
& $py -B tests\test_malom.py
& $py -B tablebase\malom.py query
& $py -B tablebase\malom.py moves 0x003386281028c005
& $py -B tests\test_malom_live.py
```

`prepare` uses three pinned small files and only downloads missing inputs. It does not join any swarm. The default script builds both isolated reference processes, the adapter DLL, benchmark and audit tools. Pass `reference` or `reader` for just that side. The audit uses the existing Zstandard import library. The adapter DLL itself needs no upstream program or compression library. Neither M1 nor MTB1 needs this build.

```python
from tablebase.malom import Reader
with Reader(mib=8) as db:
    start = 0x99000000000000
    print(db.descriptor, db.query(start).record())
    rows = db.batch([start, db.inverse(3300, 0)], order="block")
    result = db.evaluate(start)
    if result["status"] == "ok":
        print([a["turn"] for a in result["actions"] if a["preferred"]])
    print(db.stats())
```

The [native header](../tablebase/malom.hpp) implements `teacher::Source`. Link the independent [implementation](../tablebase/malom.cpp) and bcrypt.lib. `query` and `batch` return common results. `probe` and `records` retain both records, correction metadata and native secondary field. `rank(key, root, choices)` returns an Error and fills caller-owned outputs. The ordinary `teacher::evaluate` only knows WDL and decisive distance. Use `rank` for strategic groups. The [Python wrapper](../tablebase/malom.py) owns one serial handle. Close it before replacing files. One handle per concurrent caller. `batch` accepts up to 1,048,576 keys, orders by input, sector or first page, and restores input order. Prefer small batches. `rank` returns (status, root, choices) without dictionary conversion.

| Diagnostic | Meaning |
|---|---|
| `sector` | Decimal digits W,B,WF,BF in mover order. Left-pad to four digits. Different from MTB1's reserve-first ID. |
| `first, raw` | Physical slot and unsigned 24-bit word before alias resolution. `index(key)` computes this first slot. |
| `slot, resolved` | Final slot and packed word there. `inverse(sector,slot)` returns one legal-chronology literal key for a physical arrangement. Requery and skip if the resolved slot differs to avoid duplicates. |
| `S, r, d, absolute` | Sector rank, signed relative key, second field after escapes, S+r. Zero r denotes a count after resolution. `d` can be negative. |
| `wdl, dtm, rank` | Mover graph outcome, optional decisive plies, optional absolute draw class. Action fields refer to the parent mover. The nested child keeps its own viewpoint. |
| `relative, second` | Parent-corrected native comparison pair. Rule-derived terminal children have no stored pair. |
| `wdl_optimal, distance_optimal, preferred` | Entire best outcome set, Strong set including all best draws, and native Ultra-Strong set. `strong_group` and `ultra_group` are dense best-first group IDs starting at zero. Numeric move code only stabilizes display order within a group. |

On the low-level result −2 means missing WDL, −1 means absent DTM, word or slot, and INT32_MIN denotes absent signed metadata. Check the error before consuming a value. Dictionary output uses null for absent fields. Constructor failures include missing or incorrect keys. History and variant requests, invalid positions, unsupported sectors, malformed files, I/O errors, incomplete sets and contradictory backups are distinct. A failed action diagnostic has no valid optimal masks. The reader requires an immutable previously validated installation. A plausible bit flip may evade local checks. Run full validation after any storage change. Do not mix synthetic and installed roots.

### Reproduce M2B

Use the M1 Release build, M2A teacher build, verified installed files and M2A replay receipts. Regenerate missing receipts with `scripts\m2a.py diff`. Only run the synthetic comparisons in ignored scratch. No installation or transfer is implicit.

```powershell
& $py -B scripts\m2a.py solve
& $py -B scripts\m2a.py compare
& $py -B scripts\m2b.py samples
& $py -B scripts\m2b.py synthetic
& $py -B scripts\m2b.py synthetic_diff
& $py -B tests\malom_source.py
& $py -B scripts\malom_measure.py scan
& $py -B scripts\m2b.py three
& $py -B scripts\m2b.py physical_three
& $py -B scripts\m2b.py fixtures
& $py -B scripts\m2b.py diff
& $py -B scripts\malom_analysis.py
& $py -B tests\malom_cases.py
& $py -B scripts\malom_measure.py benchmark
```

Reports go to `build/m2b`. Compare numeric counts and first-failure witnesses, not timestamps. A fresh acquisition needs the separate [transfer procedure](research/MALOM_QUALIFICATION.md) and authorization.
