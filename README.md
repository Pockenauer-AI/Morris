# Morris

How much of a solved game fits in a small standalone player? This project studies Nine Men's Morris (Mühle) against fallible opponents and, separately, asks how little stored knowledge can support a **proved** strategy.

**[Play online](https://morris-ai.pages.dev/)** · [Research report](docs/milestones/M3_M15_REPORT.md) · [Project status](docs/PROJECT_STATUS.md) · [Agent comparisons](docs/BEST_AGENTS.md) · [Experiment registry](docs/EXPERIMENT_REGISTRY.md) · [Deployment](docs/DEPLOYMENT.md)

The [English](https://morris-ai.pages.dev/?lang=en) and [German](https://morris-ai.pages.dev/?lang=de) game runs entirely in the browser. Play the computer on six levels, share a board, or choose two computers and watch. Use the editor for post-placement positions. Export a replay before refreshing to keep a game.

Master combines a 698-byte network, bounded search and independently reconstructed [exact endgames](docs/research/FIVE_ENDINGS.md). With no stones left to place, three through five on each side and a fresh history, the solver can play perfectly. A complete turn includes any capture. The default match profile uses threefold repetition and 50 quiet half-moves after placement. Outcomes can differ from [history-free graph values](docs/GAME_RULES.md).

**Can you beat Master?** Yes. Save [this replay](tests/fixtures/master-loss.json) and load it in New game. On turn 21, White slides f4–g4 and gives up a draw. See [the analysis](docs/research/OPENING_STRATEGIES.md) for a defense and an explanation of how we found the game.

The [campaign summary](docs/milestones/M3_M15_REPORT.md) links the proof, controlled games and measurements. To check the saved results and publication rules using only Python 3.12 and the tracked files, run `python -B tests/test_campaign.py` and `python -B tests/test_release.py` from the repository root.

## Run the game locally

Use Node 24, Git and Python from the project directory. The preview works without either tablebase or the publisher file. On a new machine first install the pinned build dependencies in ignored project scratch. Skip this block if already installed.

```powershell
New-Item -ItemType Directory -Force build/hosting
Copy-Item configs/hosting/package*.json build/hosting
npm.cmd ci --prefix build/hosting --ignore-scripts --no-audit --no-fund
```

Test, build and serve only the emitted preview.

```powershell
node tests/web_rules.mjs
node tests/search.mjs
node tests/study.mjs
node scripts/site.mjs
$id = (Get-Content -Raw build/site/preview.json | ConvertFrom-Json).version
& "$HOME\miniconda3\python.exe" -B -m http.server 8100 --bind 127.0.0.1 --directory "build/site/builds/$id/preview"
```

Open [the local preview](http://127.0.0.1:8100/). Stop the server with Ctrl+C. See the [release checks](docs/DEPLOYMENT.md) for isolated browser tests, approved inputs, the production build and rollback.

## Research foundation

[M0](docs/milestones/M0_REPORT.md) · [M1](docs/milestones/M1_REPORT.md) · [M2A](docs/milestones/M2A_REPORT.md) · [M2B cross-checks](docs/research/CROSS_TEACHER_VERIFICATION.md) · [Performance](docs/research/MALOM_BENCHMARKS.md). Restricted M2B witnesses, its full report and the original handoff stay on the owner’s research machine. See [rights](docs/LICENSING.md) and the [research roadmap](docs/ROADMAP.md).

The [Malom API](docs/TABLEBASE_API.md#m2b--standard-ultra-strong-research-binding) is for private functional and aggregate comparison only. The standalone player, training labels and practical strategies have no Malom dependency. The exact teacher for development is egwy7 with its [MIT notice](docs/EGWY7_LICENSE.txt).

## Exact graph queries

Follow the [teacher installation and verification guide](docs/TABLEBASE_API.md) for a fresh machine. On this laptop, with the separate research build and pinned data installed, use PowerShell in this directory.

```powershell
$py = "$HOME\miniconda3\python.exe"
& $py -B scripts\egwy.py status C
& $py -B tablebase\egwy7.py query
& $py -B tablebase\egwy7.py moves --pos 00000e/000610/00/w
& $py -B tests\test_teacher.py
```

WDL is for the mover. An egwy7 draw has no distance or strategic rank. History-dependent adjudication remains separate. [Qualification](docs/research/EGWY7_QUALIFICATION.md) · [3-vs-3 proof scope](docs/research/THREE_VS_THREE_VERIFICATION.md) · [Lookup performance](docs/research/TABLEBASE_BENCHMARKS.md).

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
| [Engine](docs/ENGINE_SPECIFICATION.md) · [Encoding](docs/POSITION_ENCODING.md) · [Symmetries](docs/SYMMETRIES.md) | C++ API, C bridge, coordinates, masks and wire formats |
| [Path counts](docs/PERFT_RESULTS.md) · [Performance](docs/ENGINE_BENCHMARKS.md) | Rules regression fixtures and measured single-thread baselines |
| [Rules](docs/GAME_RULES.md) · [Architecture](docs/ARCHITECTURE.md) | State, moves, history and component boundaries |
| [Literature](docs/research/LITERATURE_REVIEW.md) · [Implementations](docs/research/EXISTING_APPROACHES.md) | Solved scope, counts and prior results |
| [Tablebases](docs/research/TABLEBASE_ANALYSIS.md) · [Rights](docs/LICENSING.md) · [Laptop](docs/HARDWARE_AND_STORAGE.md) | Teacher decision, storage and acquisition checks |
| [Research plan](docs/research/RESEARCH_STRATEGY.md) · [Benchmarks](docs/research/BENCHMARK_DESIGN.md) | Hypotheses, proof obligations and comparisons |
| [Roadmap](docs/ROADMAP.md) · [Decisions](docs/decisions/DECISION_LOG.md) · [Conventions](AGENTS.md) | Milestones, assumptions and change control |

## Reproduce the arithmetic

From the repository root with Python 3.11+ (standard library only), run `python -B scripts/count_positions.py`. On this laptop, PowerShell can use `& "$HOME\miniconda3\python.exe" -I -B scripts\count_positions.py`. This counts arrangements, symmetry classes and index slots by combinatorics. It neither plays games nor downloads anything. See the [count definitions](docs/research/LITERATURE_REVIEW.md#what-is-being-counted).

## Local data

[paths.toml](configs/paths.toml) defaults to the sibling `../Morris_Data`. Future tools should honor an absolute `MORRIS_DATA` override. Its five directories are `downloads`, `tablebases`, `datasets`, `checkpoints` and `experiment_artifacts`. Keep them outside Git. No large download is authorized by this README.

Both [egwy7](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables) and [Malom Standard Ultra-Strong](https://www.inf.u-szeged.hu/~danner/mills/) stay outside Git. Check the [rights matrix](docs/LICENSING.md) before downstream use. No project release license has been selected.
