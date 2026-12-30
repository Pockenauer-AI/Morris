# Native build and research tools

Return to the [project overview](../README.md). Run commands from the repository root. Replace the example Conda interpreter with your local Python executable where needed. These are separate from the web preview.

## Research foundation

[M0](milestones/M0_REPORT.md) · [M1](milestones/M1_REPORT.md) · [M2A](milestones/M2A_REPORT.md) · [M2B cross-checks](research/CROSS_TEACHER_VERIFICATION.md) · [Performance](research/MALOM_BENCHMARKS.md). Restricted M2B witnesses, its full report and the original handoff stay on the owner’s research machine. See [rights](LICENSING.md) and the [research roadmap](ROADMAP.md).

The [Malom API](TABLEBASE_API.md#m2b--standard-ultra-strong-research-binding) is for private functional and aggregate comparison only. The standalone player, training labels and practical strategies have no Malom dependency. The exact teacher for development is egwy7 with its [MIT notice](EGWY7_LICENSE.txt).

## Exact graph queries

Follow the [teacher installation and verification guide](TABLEBASE_API.md) for a fresh machine. On this laptop, with the separate research build and pinned data installed, use PowerShell in this directory.

```powershell
$py = "$HOME\miniconda3\python.exe"
& $py -B scripts\egwy.py status C
& $py -B tablebase\egwy7.py query
& $py -B tablebase\egwy7.py moves --pos 00000e/000610/00/w
& $py -B tests\test_teacher.py
```

WDL is for the mover. An egwy7 draw has no distance or strategic rank. History-dependent adjudication remains separate. [Qualification](research/EGWY7_QUALIFICATION.md) · [3-vs-3 proof scope](research/THREE_VS_THREE_VERIFICATION.md) · [Lookup performance](research/TABLEBASE_BENCHMARKS.md).

## Run on Windows

From the project root in PowerShell, use the installed Visual Studio C++ tools with CMake and Ninja. The build script locates them with vswhere and uses one build job. No network access or packages required. Use Python 3.11+ for the tests. The commands below use the verified local interpreter.

```powershell
.\scripts\build.cmd
$cli = ".\build\Release\morris.exe"
$python = "$HOME\miniconda3\python.exe"
& $cli inspect
& $cli moves --play a7 b6 d7 f6
& $cli validate --pos 00000e/000800/67/b
& $cli serialize --play a7 b6 d7 f6 g7xb6
& $cli perft 5 --divide
& $cli perft 2 --pos 800006/10a000/00/w --profile match --leaf
& $cli geometry
.\build\Release\native_tests.exe
& $python -B tests\test_rules.py
& $python -B tests\differential.py
.\build\Release\native_tests.exe --exhaustive
& $python -B benchmarks\run.py
```

For a quick differential pass append `--games 200 --reached 1000 --synthetic 500 --malformed 100`. Use `.\scripts\build.cmd Debug` and `--build Debug` on the differential runner for assertions. Use Release for full counts and timing. For single-config CMake on another platform configure into `build/Release` with `-DCMAKE_BUILD_TYPE=Release`. Only Windows x64 was exercised.

The CLI returns JSON. It defaults to history-free play. Select `--profile match` for the provisional 50-quiet-ply / threefold rules. A move such as `g7xb6` includes the capture in one ply. The CLI starts a fresh history at `--pos`, then applies `--play` in order.

| Start here | Use it for |
|---|---|
| [Engine](ENGINE_SPECIFICATION.md) · [Encoding](POSITION_ENCODING.md) · [Symmetries](SYMMETRIES.md) | C++ API, C bridge, coordinates, masks and wire formats |
| [Path counts](PERFT_RESULTS.md) · [Performance](ENGINE_BENCHMARKS.md) | Rules regression fixtures and measured single-thread baselines |
| [Rules](GAME_RULES.md) · [Architecture](ARCHITECTURE.md) | State, moves, history and component boundaries |
| [Literature](research/LITERATURE_REVIEW.md) · [Implementations](research/EXISTING_APPROACHES.md) | Solved scope, counts and prior results |
| [Tablebases](research/TABLEBASE_ANALYSIS.md) · [Rights](LICENSING.md) · [Laptop](HARDWARE_AND_STORAGE.md) | Teacher decision, storage and acquisition checks |
| [Research plan](research/RESEARCH_STRATEGY.md) · [Benchmarks](research/BENCHMARK_DESIGN.md) | Hypotheses, proof obligations and comparisons |
| [Roadmap](ROADMAP.md) · [Decisions](decisions/DECISION_LOG.md) · [Conventions](../AGENTS.md) | Milestones, assumptions and change control |

## Reproduce the arithmetic

From the repository root with Python 3.11+ (standard library only), run `python -B scripts/count_positions.py`. On this laptop, PowerShell can use `& "$HOME\miniconda3\python.exe" -I -B scripts\count_positions.py`. This counts arrangements, symmetry classes and index slots by combinatorics. It neither plays games nor downloads anything. See the [count definitions](research/LITERATURE_REVIEW.md#what-is-being-counted).

## Local data

[paths.toml](../configs/paths.toml) defaults to the sibling `../Morris_Data`. Future tools should honor an absolute `MORRIS_DATA` override. Its five directories are `downloads`, `tablebases`, `datasets`, `checkpoints` and `experiment_artifacts`. Keep them outside Git. No large download is authorized by this README.

Both [egwy7](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables) and [Malom Standard Ultra-Strong](https://www.inf.u-szeged.hu/~danner/mills/) stay outside Git. Check the [rights matrix](LICENSING.md) before downstream use. No project release license has been selected.
