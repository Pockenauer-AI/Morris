[![Morris AI — Compact search and provable endgames. Five stones against five, with the winning move d2 to d3 marked.](docs/assets/readme/hero.svg)](https://morris-ai.pages.dev/)

<p align="center">
  <strong><a href="https://morris-ai.pages.dev/?lang=en">Play online</a></strong> ·
  <a href="https://morris-ai.pages.dev/?lang=de">Auf Deutsch spielen</a> ·
  <a href="docs/milestones/M3_M15_REPORT.md">Research report</a> ·
  <a href="docs/milestones/M15_1_REPORT.md">Public release</a> ·
  <a href="docs/research/FIVE_ENDINGS.md">Endgame proof</a> ·
  <a href="#run-locally">Run locally</a>
</p>

# Morris AI

**How much of a solved game fits in a browser?** Nine Men’s Morris is a draw under perfect play from the standard start. Against a fallible opponent, the interesting choice is often between several moves that all draw. Which one makes the next decision hardest?

Morris AI explores that question with a **698-byte neural evaluator**, classical search and a solver that reconstructs exact endgames from the rules. The complete player is **23,200 bytes**. It runs locally in a web worker, with no server inference, paid service or downloaded tablebase.

[![Desktop game against Master. Black has selected g4 on turn 20 and can slide to either adjacent corner.](docs/assets/readme/master.jpg)](https://morris-ai.pages.dev/)

*Turn 20 in a real game against Master. Black is about to play g4–g1. Can you find White’s defense?*

<details>
<summary><strong>See the defense and replay Master’s loss</strong></summary>

On turn 21, White can hold the graph draw with **d6–f6**. Master chose **f4–g4** and lost on turn 60. Both Chrome and Firefox reproduced the game from an empty board.

Save the [replay JSON](tests/fixtures/master-loss.json), then choose **New game → Open replay** in the [game](https://morris-ai.pages.dev/). The [opening study](docs/research/OPENING_STRATEGIES.md) explains how the counterexample was found and why an exact opening book made the later handoff to search harder.

</details>

## How Master plays

![Decision path from the board and legal turns through a 44-feature neural evaluator, alpha–beta search, practical move ranking and the exact endgame check.](docs/assets/readme/architecture.svg)

1. **Represent the position.** Bitboards encode the 24 points. A complete turn includes any capture. The rules distinguish placement, sliding and flying, and track literal positions for repetition.
2. **Evaluate search leaves.** The G12 network maps 44 handcrafted, phase-aware features through 12 hidden units to three outcome scores. Features include open mills, threats and mobility. Its **579 trainable parameters** use signed INT8 weights with floating-point scales and biases.
3. **Search for a move.** Iterative deepening and alpha–beta pruning explore up to 120,000 nodes with a soft time limit. A small preference for positions with tempting opponent errors helps choose among close alternatives. Its [isolated effect was mixed](docs/EXPERIMENT_REGISTRY.md#e29--isolate-the-pressure-preference).
4. **Check the ending.** In covered positions, an independent solver can correct the proposal. It builds the necessary information on demand from the board geometry. No stored position records ship with Master.

[Browser player](website/master.mjs) · [Search](website/search.mjs) · [Model decoder](agents/compact.mjs) · [Endgame check](agents/guard.mjs) · [Game rules](docs/GAME_RULES.md)

## Playing strength

In **192 equal-budget games**, Master won 61, drew 114 and lost 17. That gives a **31.77% win rate** and a **61.46% match score** counting half a point for each draw. The paired 95% score interval was 57.03–65.89%. Both sides had up to 120,000 nodes per turn.

| Opponent | Wins | Draws | Losses | Master’s score |
|---|---:|---:|---:|---:|
| Improved classical | 27 | 36 | 1 | 70.31% |
| Linear hybrid | 22 | 36 | 6 | 62.50% |
| A12 hybrid | 12 | 42 | 10 | 51.56% |

Each pairing used the same 32 drawn openings in both colors. The result against A12 is statistically inconclusive. Against a separate full graph reference with a preference for difficult draws, Master drew 27 and lost five. These are software comparisons. Human playing strength is unmeasured.

### Choosing the model

The earlier selection tournament gave the four finalists the same search budget against **lower-budget opponents**. A separate position test asked whether each chosen move preserved the best possible win, draw or loss (WDL) under history-free graph rules.

![Selection results. Classical scored 87.50% with 175 WDL errors, Linear 92.97% with 116, A12 94.01% with 89, and G12 94.27% with 67.](docs/assets/readme/benchmarks.svg)

| What was measured? | G12 result | Interpretation |
|---|---:|---|
| Static WDL prediction | 86.14% | Classify the position using the evaluator alone |
| WDL-optimal turns | 3,533 / 3,600 · 98.14% | Preserve the best outcome after search |
| Optimal distance as well as outcome | 3,293 / 3,600 | Win as quickly as possible, delay forced losses or preserve a draw |
| Selection matches | 171 wins · 20 draws · 1 loss | 94.27% of points against the lower-budget panel |

Placement accounted for 57 of the 67 errors. The test excluded all training roots, though 213 positions had appeared as child queries in earlier work. On a separate [prospectively isolated panel](docs/EXPERIMENT_REGISTRY.md#e27--new-positions-separated-in-both-directions), G12 made **11 errors in 1,200 decisions**, compared with 30 for classical search. The panels sampled different positions.

[Comparison and uncertainty](docs/BEST_AGENTS.md) · [Methodology](docs/milestones/M3_M15_REPORT.md) · [All experiments](docs/EXPERIMENT_REGISTRY.md) · [Machine-readable results](docs/research/campaign/)

## From model size to download size

![The serialized G12 model costs 698 bytes, the full raw player 23,200 bytes, local Brotli compression 10,333 bytes and observed HTTPS delivery 11,963 bytes.](docs/assets/readme/size.svg)

The neural model is one component of the player. The rest includes the rules, decoder, search, solver, difficulty settings and worker. The two complete player files compress to **10.33 kB with Brotli**. HTTP compression and runtime allocation are separate measurements.

| Selection build | Parameters | Serialized model | Whole player | Whole player, Brotli |
|---|---:|---:|---:|---:|
| Classical | 0 | 0 B | 11,906 B | 5,559 B |
| Linear | 135 | 168 B | 14,385 B | 6,706 B |
| A12 | 579 | 698 B | 15,093 B | 7,184 B |
| G12 | 579 | 698 B | 15,093 B | 7,185 B |
| **Released Master with extended solver** | **579** | **698 B** | **23,200 B** | **10,333 B** |

Linear was the smallest learned finalist within two percentage points of the top selection score. Four-bit weights saved bytes but raised move errors in the tested alternatives. Extending the exact solver beyond the initial 3-vs-3 component added 8,107 raw bytes to G12.

<details>
<summary><strong>Compare score against total player bytes</strong></summary>

![Observed selection frontier. Classical, Linear and G12 trade larger raw files for higher scores. A12 has the same raw size as G12 and a slightly lower observed score.](docs/assets/readme/frontier.svg)

The plot uses trial builds from the same tournament. The differences among the learned finalists have substantial uncertainty. [Measurements and limitations](docs/BEST_AGENTS.md).

</details>

**Runtime.** After solving the extended endgames, tracked buffers totaled 6.79 MB. Peak Node process memory was 66.1 MiB including the runtime. In two production checks, warm search medians ranged from 65 to 178 ms on one laptop. The [deployment log](docs/DEPLOYMENT.md) separates player transfer from the full site, which also includes the interface, fonts and notices.

## Where perfect play is guaranteed

With **empty reserves, three to five stones on each side, zero quiet turns and no prior positions**, Master can play perfectly under the project’s match rules. The proof covers both colors and every legal opponent reply, including alternative captures.

![Canonical position counts by mover and opponent material. Nine sectors cover 61,612,215 symmetry classes, including 30,914,424 in five against five.](docs/assets/readme/endgames.svg)

A native retrograde solver computes the result and decisive distance of each position. A separate forward checker enumerates all legal actions. The shipped mathematical routines matched it on **61,612,215 canonical positions and 679,335,526 complete turns**, under Node.

The longest forced win takes 57 turns. Along a shortest winning strategy, every defense reaches a capture or terminal within **43 turns**. Captures reset the quiet clock. Strictly decreasing decisive ranks rule out repetitions on the winning line. This explains why the 50-turn draw rule still permits the win.

An incoming game history can change an outcome. The bounded history check withholds a match verdict when it cannot decide. **Master can lose from the standard opening.** The compact player reconstructs these nine sectors and approximates the rest of the game.

[Proof and reproduction](docs/research/FIVE_ENDINGS.md) · [Native solver](agents/endings.cpp) · [Independent verifier](tests/verify_endings.cpp) · [Production module check](tests/emitted.mjs)

## Play and analyze

<p align="center">
  <img src="docs/assets/readme/mobile.jpg" width="38%" alt="Mobile German game against Meister. Black selects a stone and sees two available destinations.">
  &nbsp;&nbsp;
  <img src="docs/assets/readme/study.jpg" width="38%" alt="Five-against-five study in German. An arrow marks d2 to d3, the first move of a 57-turn forced win.">
</p>

Play against the computer, share a local board or watch two computers. Choose **Beginner, Easy, Normal, Club, Expert or Master**. The first two deliberately make mistakes. [Paired calibration](docs/EXPERIMENT_REGISTRY.md#e17--difficulty-calibration) checked every adjacent level.

In **New game → Watch AI**, choose 0.75, 1.5, 2.5, 4 or 6 seconds per move. Change the interval during play or choose **Pause → Step** to advance one turn at a time.

Switch between English and German, use keyboard controls, request a hint, undo a move, edit a position or explore six studies. Export a replay before refreshing. Once the page loads, decisions run entirely on your device.

<details>
<summary><strong>Explore the interactive research page</strong></summary>

[![The Research page explains the evaluator, search budget and downloadable player.](docs/assets/readme/research.jpg)](https://morris-ai.pages.dev/?lang=en#research)

</details>

## Run locally

Use Git, Node.js 24 and Python 3.12. The preview needs no tablebase, GPU, account or publisher record. Run these commands in PowerShell to install just the pinned bundler in project scratch.

```powershell
git clone https://github.com/Pockenauer-AI/Morris.git
Set-Location Morris
New-Item -ItemType Directory -Force build/hosting
npm.cmd install --prefix build/hosting --no-save --ignore-scripts --no-audit --no-fund esbuild@0.28.2
node scripts/site.mjs
$id = (Get-Content -Raw build/site/preview.json | ConvertFrom-Json).version
python -B -m http.server 8100 --bind 127.0.0.1 --directory "build/site/builds/$id/preview"
```

Visit http://127.0.0.1:8100/ and stop the server with Ctrl+C. To check the saved evidence, rules and search, run the following from the repository root.

```powershell
python -B tests/test_campaign.py
python -B tests/test_release.py
python -B tests/test_showcase.py
node tests/web_rules.mjs
node tests/search.mjs
node tests/history.mjs
```

### Run on Windows

The [native build and reproduction guide](docs/LOCAL_RESEARCH.md#run-on-windows) covers MSVC, differential tests, exhaustive checks and optional external data. The [experiment registry](docs/EXPERIMENT_REGISTRY.md) records seeds, inputs, failures and reproduction commands. Repeating historical training and full evaluations requires separate data and local artifacts.

## Repository guide

| Directory | Contents |
|---|---|
| [website](website/) · [agents](agents/) | Playable client, search, model decoder and exact solvers |
| [engine](engine/) · [tests](tests/) | C++ rules, Python oracle, browser tests and independent proof checks |
| [training](training/) · [experiments](experiments/) | Supervised fitting, controlled matches and postgame evaluation |
| [tablebase](tablebase/) · [configs](configs/) | Research readers, experiment definitions and dependency locks |
| [scripts](scripts/) · [benchmarks](benchmarks/) | Build, release and performance tools |
| [docs](docs/) | [Campaign report](docs/milestones/M3_M15_REPORT.md), [proof](docs/research/FIVE_ENDINGS.md), [known weaknesses](docs/research/OPENING_STRATEGIES.md) and [next questions](docs/NEXT_ACTIONS.md) |

The next research priority is reducing late-placement errors at the same time and size budget. Physical mobile devices and Safari remain untested.

## References and rights

- Ralph Gasser, [Solving Nine Men’s Morris](https://library.slmath.org/books/Book29/files/gasser.pdf).
- Gábor E. Gévay and Gábor Danner, [Calculating Ultra-Strong and Extended Solutions for Nine Men’s Morris](https://arxiv.org/abs/1408.0032).
- [egwy7](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables) supplied the supervised outcome labels. The project includes the [MIT notice](docs/EGWY7_LICENSE.txt) and the [approved model record](configs/release-model.json). The original tables stay external.
- [DM Sans](website/fonts/dm-sans-OFL.txt) and [Fraunces](website/fonts/fraunces-OFL.txt) are distributed under SIL OFL 1.1.

**No project-wide software license has been granted.** The original work remains under copyright. The separate notices apply to their respective components. Malom data and strategic labels are excluded from the release and from learning. See the [rights review](docs/LICENSING.md) and [asset provenance](docs/assets/readme/README.md).
