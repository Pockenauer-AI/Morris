# Engineering boundaries

M1 implements the rules core, a small C interface, a JSON CLI, independent verification and engine benchmarks. M2A implements a separate graph teacher and research tools. Other components below are proposals. There are no teacher, training or UI dependencies in the engine.

## Implemented in M2A

The [research build](../tablebase/CMakeLists.txt) consumes M1 headers. The [common API](../tablebase/teacher.hpp) separates position values, batch order and complete-turn labels. The egwy7 [index](../tablebase/index.hpp) and [MTB1 reader](../tablebase/reader.hpp) feed a serial opaque [C handle](../tablebase/bridge.cpp) and [Python binding](../tablebase/egwy7.py). The binding preserves row status and input order. The CLI delegates M1 notation to the existing inspector. Read [usage and errors](TABLEBASE_API.md) before generating any labels.

Two independent comparison paths remain outside that binding. A separate DLL wraps the pinned upstream code in its own binary to avoid clashes with M1 types. A standalone [retrograde target](../tests/retro.cpp) links neither reader. Only the subsequent [comparison](../tests/compare_three.cpp) sees the solution file and teacher. The API reserves a strategic rank. A later adapter must retain any additional rank correction and tie semantics separately.

## Implemented in M1

The CMake interface target `morris_core` exposes C++20 headers. Geometry and encoding feed position-only rules. History wraps those rules. Symmetry and notation are separate modules. Perft accepts a match but uses direct make/unmake on graph runs. The CLI and DLL compile against the same headers. The [C bridge](../engine/api.h) exchanges numeric values through caller-owned buffers. The [Python oracle](../tests/reference.py) shares no rule code and uses diagram order. Only [the coordinate adapter](../tablebase/coordinates.hpp) knows the alternative numbering.

The measured MSVC toolchain already supports standard bit operations and compile-time geometry. A small fixed-buffer core has no per-turn allocation, avoids a new runtime or toolchain, and leaves a route to WebAssembly through a C boundary. Browser compilation, memory ownership in JS and cross-platform performance remain unverified. Consult the [engine contract](ENGINE_SPECIFICATION.md), [wire layout](POSITION_ENCODING.md), [transformations](SYMMETRIES.md) and [benchmarks](ENGINE_BENCHMARKS.md).

## Dependency direction

    tests ───────────────────▶ engine ◀────────── agents ◀──── website
                                 ▲                 ▲
                         tablebase adapters       models (approved exports)
                                 ▲                 ▲
                           training ───────────────┘
    benchmarks ──────────▶ engine, agents, reference adapters
    experiments ─────────▶ pinned configs, runners and manifests

- **engine/** owns a deterministic, side-effect-free rules core, notation, apply/undo, terminal checks, symmetry and optional match adjudication. Prefer a small portable C++20 library with a narrow C-compatible interface for native and eventual WebAssembly reuse. Test against a simple independent generator. Windows already has MSVC. No UI, table format, framework or random policy inside.
- **tablebase/** defines neutral contracts, coordinate conversion, integrity and partial-coverage behavior. Research workers may use original code under its own terms. Keep upstream builds and database files external. No teacher dependency in the portable engine.
- **agents/** shares a decision interface for exact reference, heuristic, learned and hybrid agents. Specify budgets by nodes or time, deterministic tie policy or explicit RNG, and whether external knowledge is allowed. Report chosen legal turn, completed depth, nodes and optional diagnostics.
- **training/** handles sampling, validation and export with an isolated Python environment. **benchmarks/** owns independent adjudication, timing and scoring. **experiments/** stores reviewed recipes and summaries. **models/** is reserved for explicitly approved small releases. **website/** later consumes only the approved engine, policy and any measured auxiliary assets, preferably in a client worker.
- **scripts/** holds reproducible utility checks and the Windows build. **tests/** holds small generated or manually defined fixtures and cross-language parity tests. **configs/** stores portable defaults. Neither Python nor a live table service should be assumed in the release client.

## Exchange contract for later milestones

Use [standard completed turns](GAME_RULES.md). Include schema version, rules ID, bit numbering, fixed colors, mover, reserves and masks. IDs and file offsets are 64-bit. A full history profile belongs in a separate match object. The teacher must reject a request for exact history-aware values it cannot represent.

A request identifies a batch and sequence numbers, requested fields and teacher revision. Responses retain sequence, perspective, coverage result, WDL, optional decisive plies, sector and draw class, plus zero or more (full action, child WDL in parent perspective, parent distance, relative rank, tie group) records. Use explicit missing values. Report unsupported rules, illegal input, missing sector, corrupt record and timeout distinctly. A root may have a valid scalar even when its action set is incomplete. Never use a partial maximum as an exact label.

The engine supplies legal actions. Normalize mover once, transform the child to teacher coordinates, query, restore perspective and associate with original actions. Cache using teacher digest, rule version, canonical turn and requested fields. For actual match search add sufficient history or bypass reuse. Tests must cover opposite movers, all 16 transforms, tied victims, terminal children, symmetry redirects and failed queries. See [teacher calculations](research/TABLEBASE_ANALYSIS.md).

## Data flow and configuration

1. Read [paths.toml](../configs/paths.toml) from the repo. Resolve its default against the repository root independent of shell working directory. An absolute `MORRIS_DATA` overrides it. Resolve links and reject roots inside the repository. This is the contract for future programs. The M0 arithmetic script needs no data root.
2. Keep original downloads under `downloads/`, versioned read-only installations under `tablebases/`, bounded reusable shards under `datasets/`, resumable models under `checkpoints/`, traces and large results under `experiment_artifacts/`. Include source URL, timestamp, rights decision, digest, bytes, key ID and verification level in a local manifest. Verify a staged file before renaming on the same volume.
3. Group requests by partition, deduplicate children, reorder responses back to sampler order, then feed bounded queues with backpressure. Record seeds, split version, strata and sampler cursor for restart. No default corpus dump. Use a long-lived CLI first. Determine whether binding, mapped I/O or decoded block caches help by measuring the bottleneck.
4. Save a small manifest per experiment with repository revision and dirty state, toolchain and dependency versions, data IDs, config digest, seed streams, budgets, hardware, outcome intervals and artifact sizes. Keep raw bulky artifacts external. For deployment verify the actual exported precision, legal moves, parity, startup and offline behavior. A teacher-assisted research result and a standalone result require separate records.

[Licensing](LICENSING.md) and [resource planning](HARDWARE_AND_STORAGE.md) apply at every boundary. No cloud backend is planned.

## M2B research boundary

The ordinary engine and MTB1 paths are unchanged. [Malom](../tablebase/malom.hpp) implements the existing Source contract and a lossless diagnostic extension. A serial in-process DLL serves the research Python caller. It shares the M1 geometry, has no dependency on the upstream Malom binaries, and uses Windows BCrypt only for key identity. The separate test and benchmark programs link project code. Only the audit executable additionally needs the existing Zstandard runtime.

[Reference generation](../scripts/malom_reference.py) mechanically adapts pinned source in ignored scratch. The resulting two GPL test processes take trusted batches through standard streams, use one upstream sector hash at a time, and share no engine linkage. The Visual Basic reference generates moves. The C++ reference reports raw and resolved reads and compares corrected child lists. The Python harness independently applies legal actions with the M1 diagram oracle. This decomposition avoids a process per position and the upstream GUI's multi-sector cache. It does not purport to run the bundled executable. Keep generated sources, all teacher data, bindings and reference executables out of browser builds. [Rights](LICENSING.md) and [validation](research/CROSS_TEACHER_VERIFICATION.md) are separate gates.
