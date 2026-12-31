# Morris AI · M3–M15 campaign report

> Historical snapshot from 30 December 2026. [M15.1](M15_1_REPORT.md) subsequently made the repository public and updated the site without changing the player files.

[Play in English](https://morris-ai.pages.dev/?lang=en) · [Deutsch](https://morris-ai.pages.dev/?lang=de) · [Agent comparisons](../BEST_AGENTS.md) · [Reproduction and results by experiment](../EXPERIMENT_REGISTRY.md) · [Production record](../DEPLOYMENT.md)

**30 December 2026 UTC.** Can a small, entirely local player win against varied fallible opponents while preserving as much of the solved game's value as possible? How much perfect play can a browser reproduce independently?

**Master** is our strongest validated practical player. It scores **61.46%** against three other finalists given the same 120,000-node ceiling, with **61 wins, 114 draws and 17 losses**. The production player is 23,200 bytes including its rules, worker, 698-byte model, search and independently reconstructed endgames. With three through five stones per side, empty reserves and a fresh match history, it can play perfectly. Earlier in the game it can lose. [A 60-turn counterexample](../../tests/fixtures/master-loss.json) reproduces from the normal start in both browsers.

## 1. What we measured

[Rules](../GAME_RULES.md) · [Engine](../ENGINE_SPECIFICATION.md) · [Split and sampling plan](../../configs/study.json) · [Frozen candidate protocol](../../configs/contenders.json)

- One action is a whole turn including any compulsory capture. A board omits turn information. A decision position also identifies the mover and both reserves. A pending removal belongs to its original turn. For repeated positions the actual colors, point masks, hands and side to move matter. A canonical learning key cannot adjudicate repetition.
- In `std-graph-v1`, a win, draw or loss (WDL) is +1, 0 or −1 for the mover. A blocked or material-lost mover loses. Infinite play draws. Back up every legal child to parent perspective exactly once. Preserve all tied best moves. Decisive distance counts complete turns, minimizing the time to win and maximizing resistance at a loss. A missing child invalidates the optimal set.
- A graph error gives up a win or turns a draw into a loss. Exact distance progress is stricter. A graph loss cannot be made worse on WDL alone. Counts include these roots in the denominator where stated. Static classification accuracy, move quality and game score answer different questions.
- In `std-match-v1`, a third literal occurrence or 50 quiet half-moves after placement draws, subject to terminal precedence. A game cutoff is censored. Match score counts one per win and half per draw. Graph errors during matches use separate history-free adjudication and do not establish the true result from an arbitrary clock.
- Separate Node processes received player code, inputs and any assigned parameters. They had no runtime reference dependency. The Python harness used the M1 native engine for replay and [pinned egwy7](../TABLEBASE_API.md) for offline WDL and distance. Match comparisons swapped seats on the same prefixes. Percentile intervals resampled whole openings with both seats and all opponents, 10,000 times with seed 6011 unless specified. They characterize these panels. We have no human or general tournament rating.

### Baseline and data quality

The [private baseline](https://github.com/Pockenauer-AI/Morris/commit/842f6e12653e31ebe76c1c6aa3872bb4ae35e53d) retained M0–M2B and excluded local-only evidence. The 65 reference digests, 36 initial tests and 5,140,800 leaves at depth five passed. Differential testing covered 156,175 complete actions at 6,000 positions and 160 games. The [control agents](../../agents/controls.py) cover random, capture, handcrafted, WDL-only, shortest-win / longest-loss, independent pressure and a restricted private comparison. WDL-only selection can waste a win by cycling. Shortest-win play supplies progress. The two private comparison games were draws. No Malom signal entered selection, model fitting or the public agent.

[E02](../research/campaign/e02.json) combined 4,200 forward games and contiguous canonical windows in 25 sectors. The sampler rejected 4,259 aliases. For F1 (`morris-f1-1009`) minimize the mover-relative masks over 16 maps, include both hands and hash into 80/10/10 partitions. Of 275,672 unique families, 203,344 had witnessed play. The 220,650 training and 27,562 validation labels took 32.812 s including generation and I/O, about 7,565 labels/s. The other 27,460 stayed masked during training. Value learning avoids full move labels. The separate policy pilot used 20,000 training roots with 307,225 actions.

**Separation matters.** No E14 evaluation root coincided with a training root. A later [adjacency audit](../EXPERIMENT_REGISTRY.md#e26--reproducibility-and-neighboring-positions) found 213 test families among the one-turn child queries for an earlier policy pilot and mining. G12 received supervised targets only for the designated training roots. We therefore also report the 1,041 more isolated E14 roots and the new prospectively separated E27 panel below. Neither analysis establishes independence of every longer path or internal search leaf.

## 2. What improved the agent

**Classical search.** The [engine](../../website/search.mjs) uses iterative deepening, negamax, alpha–beta, principal variation search, move ordering, killer and history heuristics, and phase-sensitive mill, threat, mobility and material features. Transposition scores require an empty reversible history. Other entries aid ordering only. At 1,800 nodes on 1,800 validation roots, one-ply play made 187 errors, plain search 116, improved ordering 108 and the stronger cached search 100. Symmetry hashing gave 101 and capture extensions 116. Conservative reductions on late quiet moves retry at full depth on fail-high. This selective search is approximate. All 80 shallow minimax checks passed, including a regression for reserves in a low-material placement.

**Learning and search.** [E04–E05](../research/campaign/e04.json) compared linear, ReLU, distance and set-valued policy learning. Each input describes the mover and opponent, with line occupancy, threats, material, hands and mobility. The policy target mixed all optimal WDL actions with the optimal-distance subset. At the same 1,800-node ceiling the v24 value hybrid reduced errors from 100 to 70. Its direct quantized successor evaluation missed 101, a direct p64 policy missed 150 and learned move ordering alone missed 105–108. A larger network improved static classification but consumed more time per leaf.

**Targeted retraining.** [E07](../research/campaign/e07.json) found 956 mistakes in 20,000 training decisions at 600 nodes. We expanded the neighborhoods of failures, correct alternatives and tactical transitions, keeping separate validation families. On 1,200 related roots a24 reduced errors from 88 to 85 while unique correct choices fell from 196 to 193. [E12](../research/campaign/e12.json) added legal trajectories from a mixture of stronger local players. In total 220,650 original, 171,689 mined and 250,281 further families supplied 642,620 training positions. Only egwy7 supplied supervised WDL. The [G12 export](../../configs/release-model.json) used 44 → 12 → 3 units, ReLU, seed 3001 and validation-selected epoch 16. The [retraining check](../research/campaign/retrain.json) reproduced the learning curve and byte-identical exported parameters.

**Compression.** Signed INT8 per output channel, FP32 biases and scales and a small JS decoder were the best trade here. [E09](../research/campaign/e09.json) reduced A12 from 698 to 416 bytes with four-bit weights, raising its errors from 74 to 82. Mean correction gave 84. Linear dropped from 168 to 102 bytes and rose from 84 to 127 errors. An integer first layer gave inconsistent speed gains. Compact decoder parity passed on 29,976 scores per tested model and the final G12 packing check on 29,279 scores. The project used CPU NumPy and a worker with typed arrays. Larger sweeps, reinforcement learning and a separate WASM runtime lacked a demonstrated advantage at this size and speed.

## 3. Selection and size tradeoffs

[Development league](../research/campaign/e13.json) · [Blind decisions](../research/campaign/e14.json) · [Paired matches](../research/campaign/e15.json) · [Sizes and latency](../BEST_AGENTS.md)

The [lock at 1e18f2c](https://github.com/Pockenauer-AI/Morris/commit/1e18f2c) selected all contenders within two percentage points of the top match score for a tie-break on graph safety, severe errors and then weight bytes. It required a meaningful gain over classical for a learned release. E14 used 2,400 witnessed and 1,200 synthetic roots, seed 2002. Each decision was recorded without accompanying labels. E15 used 32 drawn opening families, seed 4027, both seats and three held-out proxy variants. All four contenders had the same search ceiling and the first exact flying component. Opponents had lower budgets. All 768 games completed.

| Frozen player | Parameters / weight B | Full raw / Brotli B | Errors / 3,600 | Unique correct / 361 | W / D / L | Score |
|---|---:|---:|---:|---:|---:|---:|
| Improved classical | 0 / 0 | 11,906 / 5,559 | 175 | 283 | 151 / 34 / 7 | 87.50% |
| Linear | 135 / 168 | 14,385 / 6,706 | 116 | 311 | 170 / 17 / 5 | 92.97% |
| A12 | 579 / 698 | 15,093 / 7,184 | 89 | 316 | 171 / 19 / 2 | 94.01% |
| **G12** | **579 / 698** | **15,093 / 7,185** | **67** | **327** | **171 / 20 / 1** | **94.27%** |

The simpler classical development build was 9,104 B raw, 4,411 B Brotli. It did not enter E15. The improved classical finalist was the smallest finalist and fastest at 85 ms median. **Linear** was the smallest learned contender within the match band. G12 delivered the best observed score and fewest errors. A12 essentially ties it on bytes and match score. The deployed extension below spends another 8,107 raw bytes over the frozen G12 build to guarantee a larger domain. These are measured choices on the size–strength frontier. No global optimum is claimed.

G12 preserved WDL in 3,533 of 3,600 decisions and optimal progress in 3,293. It gave up 35 wins to draws and 32 draws to losses. There were 1,123 winning, 1,927 drawn and 550 losing roots. Errors by phase were 57/1,154 placements, 10/2,113 slides and 0/333 flights. The error rate was 1.86% (stratified 95% interval 1.32–2.45%), 3.00 percentage points below classical (2.27–3.78). Its 86.14% root classification accuracy and 84.60% balanced recall trailed A12 at 86.47% and 85.17%. E14 throughput was approximately 600,000 searched nodes/s for G12 and 987,000 for classical. The node ceiling does not equalize wall time.

E15 G12 score was 94.27% (91.93–96.35%). The paired advantage over improved classical was 6.77 percentage points (2.86–10.68). Its smaller margins over Linear (+1.30) and A12 (+0.26) were inconclusive. The selected model, search and pressure settings stayed fixed after this test.

**Stricter checks.** On the 1,041-root sensitivity subset, G12, A12, Linear and classical missed 24, 31, 33 and 48 respectively. The [E27 lock](../../configs/separation.json) excluded exact endgames and required distinct families with no one-turn edges in either direction to 966,890 prior families or another new root. [E27](../research/campaign/separation.json) yielded 11, 15, 21 and 30 errors respectively in 1,200 new positions, half late placement and half movement. G12 made eight win-to-draw and three draw-to-loss errors, 170/176 correct unique choices and 1,093/1,200 optimal-distance choices. Its 0.92% error estimate (0.42–1.50%) applies to this different mixture. A12 was better on distance with 1,112. Do not pool the rates.

## 4. Practical strategy and adversarial play

**What pressures opponents?** The [independent exact control](../../agents/pressure.py) ranks safe draws using estimated reply probabilities, immediate losing replies and a bounded second chance on likely defenses. Across 128 witnessed draws and seven proxy behaviors, opponent errors within two decisions increased from 176/896 with neutral safe play to 277/896 with two-step pressure, +11.27 percentage points (7.48–15.40). This is an opportunity rate against those proxies. The [standalone player](../../agents/practical.mjs) approximates pressure at the root, spending at most 16% of its node budget on the additional analysis. It cannot certify every choice outside the solved domain.

[E11](../research/campaign/e11.json) paired 960 development games at 12,000 nodes. A12 with solver, conservative reductions and pressure achieved 58/32/6 against the three proxies, compared with 33/32/31 for classical with the solver. Its gain over A12 with the solver alone had an interval spanning zero. A smaller pressure bonus on its own worsened results. The combined configuration and consistent gains from the learned search drove the final protocol.

A [fresh pressure-only comparison](../research/campaign/preference.json) used 32 new prefixes, seed 6257. Directly against the identical 120k G12 with the preference disabled, Master went **10/47/7**, or 52.34% (46.09–57.81%). Against a common 12k G12, Master went **19/41/4** with the preference and **27/34/3** without. The paired change was −7.03 percentage points (−15.63 to 0). The fixed player with pressure made 38 errors in 2,002 decisions versus 31 in 1,870 without. Thus the strongest evidence supports learned evaluation plus search. A general benefit from the standalone pressure bonus remains unproven. We retained the locked choice as specified in the [diagnostic protocol](../../configs/pressure-check.json).

### Fresh matches and failure cases

The [equal-budget confirmation](../research/campaign/confirm.json) used 32 new drawn openings, both seats and 120,000 nodes per side, seed 4639. E21 [checked every affected continuation](../research/campaign/qualification-five.json) after broadening the player to five stones, replayed both seats of changed pairs and reviewed all 384 games from the two main panels. Both sets of match outcomes remained unchanged. The table reports the rechecked decisions. The E15 panel is for selection. The E18 comparison is the stronger evidence about similarly resourced opponents.

| Opponent | Master as White W / D / L | As Black | Combined | Graph errors / moves |
|---|---:|---:|---:|---:|
| E15 · classical 1,700 | 28 / 4 / 0 | 27 / 5 / 0 | 55 / 9 / 0 | 25 / 1,436 |
| E15 · classical 8,500 with 10% lapses | 31 / 1 / 0 | 29 / 2 / 1 | 60 / 3 / 1 | 21 / 1,195 |
| E15 · positional traps 4,800 | 30 / 2 / 0 | 26 / 6 / 0 | 56 / 8 / 0 | 20 / 1,364 |
| **E15 total** | **89 / 7 / 0** | **82 / 13 / 1** | **171 / 20 / 1** | **66 / 3,995** |
| E18 · improved classical | 16 / 16 / 0 | 11 / 20 / 1 | 27 / 36 / 1 | 26 / 1,948 |
| E18 · Linear | 10 / 20 / 2 | 12 / 16 / 4 | 22 / 36 / 6 | 26 / 1,923 |
| E18 · A12 | 8 / 20 / 4 | 4 / 22 / 6 | 12 / 42 / 10 | 34 / 1,946 |
| **E18 total** | **34 / 56 / 6** | **27 / 58 / 11** | **61 / 114 / 17** | **86 / 5,817** |

E15 converted 171/175 games with a theoretical win available and gave up 33/1,867 drawn turns. A lost draw at `002280/000060/67/b` followed d6 instead of b4, the sole defense. A separate win-to-loss mistake was later recovered. E18 converted 61/77 opportunities and gave up 57/4,347 drawn turns. The E18 points interval was 57.03–65.89%. Against A12 alone it was 51.56% (44.53–58.59%), an unresolved comparison. The E18 opponents used their frozen versions. The seat pairs are correlated, as are consecutive decisions.

Against the full graph reference with independent pressure, current Master drew 27 games and lost five in **32** fresh games, all five losses as White. It lost seven of 1,378 graph draws in 1,444 decisions. In the separate [targeted opening test](../research/OPENING_STRATEGIES.md), White's f4–g4 on turn 21 abandoned a draw. Two legal moves held, including d6–f6. Chrome and Firefox each reproduced all 30 of Master's White moves, then exported and reloaded the loss. This proves beatability of the observed player from the ordinary start. It does not estimate a typical opponent's chance of winning.

## 5. What can be proved

**The independent component.** The [complete proof, sector counts and code](../research/FIVE_ENDINGS.md) cover both colors and every disjoint arrangement with each side holding 3, 4 or 5 stones, both hands empty. Three may fly. Four and five slide. A turn includes every permissible victim choice where a capture is required. A transition stays inside the domain or terminates by loss of material or mobility. Reachability from the initial game is unnecessary for this claim.

1. Reverse propagation from terminal losses and captures into already solved sectors computes a signed rank. Zero denotes draws. Decisive magnitude is distance plus one. Winning choices lower the rank magnitude and every reply from a loss does so. Draws have a safe continuation and no winning move. Infinite safe cycles draw.
2. A distinct native forward checker built on M1 regenerates all legal actions, verifies the optimal ordinal, rank, reduced distance and outcome streams and checks all 16 spatial images and both color assignments. All nine sectors comprise 61,612,215 symmetry classes, 944,178 wins, 47,344 losses, 60,620,693 draws and 679,335,526 complete turns. With physical colors and orientations there are 1,969,004,884 turn positions before histories.
3. [E28](../research/campaign/emitted.json) streams each representative and move to the hash-verified production modules with an inspection-only export list. Under Node the minified mathematical routines matched every rank, ordered action, action merit and first optimum. They also selected a rank-correct turn on every nonterminal fresh representative. Integration and real browser tests were sampled. This is separate from tests of the source and from comparisons to the historical teacher.
4. The longest forced win is 57 turns. Along every shortest winning action and every possible defense, the maximum time to a capture or terminal is 43. Strict descent prevents repetition and capture clears the reversible suffix. Thus a fresh match with zero quiet turns and no prior positions attains the graph result despite the 50-turn rule. The practical [history check](../../agents/clock.mjs) can resolve additional cases and withholds a match result if it exhausts 4,096 states. Of 414 deliberately difficult prior histories checked by a separate finite search, 319 changed the result. Arbitrary incoming histories remain outside the exhaustive guarantee.

**Storage.** Measured Brotli quality 9, per-sector sums, excluding index and decoder. One chosen optimal ordinal per class took 433,516 B, full ranks 206,246 B, a recoverable partial distance representation 170,469 B and pure outcome 157,124 B. The corresponding nine egwy7 files occupied 307,244 B. Directly storing one policy was larger than storing ranks. The browser solves the sectors on demand with **zero stored table records**, reconstructing a sparse set of 44,566 decisive classes for 4v5, 5v4 and 5v5 and using separate rules for the flight cases. This spends CPU and RAM at first use.

**The opening limit.** A separate [finite strategy](../research/OPENING_STRATEGIES.md) preserved reference outcomes and progress against all of the first six opponent placements for either assigned color, through plies 13 or 12 respectively. The independent traversal counted 83,976,200 move histories. The serialized policy used 281,789 B plus 3,050 B of reader code and 64 B of digest. The boundary values depend on egwy7. This establishes finite teacher-relative safety only. Switching to Master after three or six such replies yielded 67.19% or 68.75% against varied software controls, below 80.47% for ordinary Master. We left the opening strategy out of the product. Full-game perfection would require a closed strategy through the remaining placements and movement with safe cycles and guaranteed progress. No such certificate was obtained.

## 6. The public game

[Production](https://morris-ai.pages.dev/) · [deployment-specific address](https://2e46709d.morris-ai.pages.dev/) · [tested manifest](../research/campaign/public-five.json) · [build, verification and rollback](../DEPLOYMENT.md)

Cloudflare Pages Free serves a static HTTPS site. Production uses [revision e8dcaf5](https://github.com/Pockenauer-AI/Morris/commit/e8dcaf5253442718b813e82a05c0871a2898c049) from private main, version `4d6f2750a6b94dcedf7e`. The [Free limits](https://developers.cloudflare.com/pages/platform/limits/) accommodate all twelve output files. This work incurred no purchases or paid inference. We used the free provider subdomain and static serving. Account-wide billing was outside the audit.

Play the computer as either color, share a local board or watch two computers. Master is the default. English and German cover the controls, rules, game feedback, analysis and credits. The owner confirmed the three public disclosure fields. Corrected a double-encoded **Wörgl** and added spelling checks in both the build and actual browsers. The game has highlighted moves and captures, keyboard play, undo, restart, move review, position setup, six studies, model estimates, hints and replay import/export. Saved replays are local. Export before refreshing. There is no remote opponent service.

**Six levels earned their place.** Beginner, Easy, Normal, Club, Expert and Master use different decision policies or budgets. An early Easy won 31/32 against a simple capture player, so we reduced its use of one-turn planning to one turn in four. The [final adjacent tests](../research/campaign/difficulty.json) gave the stronger side 28/0/4, 32/0/0, 26/4/2, 21/6/5 and 25/7/0 respectively. In a separate [accessibility trial](../research/campaign/access.json), a basic capture-and-block player won 227/240 against Beginner, 145/240 against Easy and 2/240 against Normal. These are software opponents. Human difficulty needs actual user testing.

| Production measurement | Chrome 159 | Firefox 162 |
|---|---:|---:|
| Ready including network idle | 1,294 ms | 1,102 ms |
| Cold worker including delivery and one rejected request | 256 ms | 92 ms |
| First measured search | 83 ms | 153 ms |
| Warm search median / p95 | 65 / 69 ms | 145 / 200 ms |
| Slowest measured solved response with construction | 155 ms | 402 ms |
| Offline decisions matching reference / requests | 43 of 43 / 0 | 43 of 43 / 0 |

A [second public check](../research/campaign/recheck-public.json) at 23:17 UTC confirmed the same files. In that run the warm median / p95 was 149 / 187 ms on Chrome and 178 / 194 ms on Firefox. The two runs show timing variability on the same laptop. The player still transferred 11,963 B in each browser. Firefox received 65 additional compressed bytes in the app and style files at identical decoded digests.

All eleven served assets matched digests. Both browsers completed a 52-turn local game, 57-turn solved study and 18-turn game against Master. No missing assets, outside requests or console errors. The test covered restart, cancellation, navigation, keyboard, moves, captures, both languages and viewports 320–1440 CSS pixels wide. Tests used a laptop and simulated viewport widths. Physical phones and Safari were untested. After load, the isolated worker needs no network. Offline reloads depend on the browser cache.

- **Player** · 23,200 B raw, 11,512 gzip, 10,333 Brotli and 11,963 measured HTTPS body bytes. The rules and worker include the search and model. The soft 1,100 ms search ceiling may change a move on slower devices.
- **Site** · 179,162 B for gameplay, 117,460–117,525 B delivered. All notices included, 189,000 B served files and 121,806–121,871 B delivered. The build totals 189,436 B with the 436-byte header configuration. Body measurements exclude protocol overhead.
- **Memory** · 2,552 B for decoded model buffers. All tracked buffers grew from 21,007 B at load to 1,141,049 B with a player and 6,786,997 B after larger endgames, stable over three repetitions. Node heap used 8,107,312 B after final collection. Peak process RSS was 67,708 KiB including runtime. These are overlapping measurements in a controlled Node process. Browser-wide RAM was not isolated.
- **Delivery** · [Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) from a locally approved command. The GitHub CLI could not enumerate authorized app installations and the new repository had no CI credentials. The release script tests, verifies approved inputs and public output, pushes main, verifies GitHub's SHA, deploys just the static files and checks production. No remote push trigger, branch previews or CI secret creation. A first post-upload check correctly rejected an older version during propagation. Verification later passed without another upload. A readiness test covers this case.

### Distribution and privacy

[Licensing record](../LICENSING.md) · [approved parameters](../../configs/release-model.json) · [MIT notice](../EGWY7_LICENSE.txt) · [dataset card at the pinned revision](https://huggingface.co/datasets/egwy7/nine-mens-morris-tables/blob/a08e2ecd05590ffaf6c045efcac3c5b06b914e10/README.md)

The approved release includes only the selected INT8 parameters, project game code and design, two locally served fonts with their OFL notices and the egwy7 notice. Malom rights for learning and redistribution remain unresolved. No Malom records, private reader, restricted strategy signal, opening records, full tables, label files, secondary weights, credentials, source maps or research logs accompany the game. The deployment has no paid backend, accounts, advertising or application analytics. The hosting service handles the HTTPS connection.

## 7. Reproducing the result

- Use [Windows setup](../../README.md) with Node 24.12.0, CPython 3.12.5, NumPy 2.4.5, psutil 7.2.2 and the existing MSVC Release toolchain. [Build](../../configs/hosting/package-lock.json) and [browser QA](../../configs/qa/package-lock.json) have separate project-local locks. No teacher installation is needed for the public game, preview or receipt consistency tests.
- Run the commands below at the repository root with the documented tools and local build dependencies. The release command without arguments tests and previews only. The six campaign consistency checks reconcile the committed summaries independently of the external corpus. The [deployment procedure](../DEPLOYMENT.md) distinguishes a local preview, verification and a new approved publication.
- For independent game research, first configure the external data root as in [paths](../../configs/paths.toml). The [registry](../EXPERIMENT_REGISTRY.md) specifies each program, seed and dependency order. Use the original snapshots for the frozen contenders and their historical hashes. Keep existing logs, raw labels, unreleased weights and independent certificate streams outside Git. The private source repository alone cannot reconstruct every historical measurement without those inputs.
- [Release reconstruction](../research/campaign/reproduction.json) rebuilt all 12 approved outputs byte for byte from the pinned 30 reviewed inputs, lock, local build tool and confirmed notice. This clean source extraction had no teacher paths. The model check independently recalculated the F1 partition of 697,642 rows, checked 670,182 known WDL/distance pairs, retained all 27,460 masked rows and repeated the same fit. This was an isolated reproduction on the same laptop.
- A separate clean Git export of `bd62a9d` held 307 files totaling 2,788,980 bytes. Without a local build tree, Git metadata or configured research path, both Python receipt and publication tests passed along with seven JS suites for rules, metrics, search, studies, practical play, history and release readiness. The public release checks used actual Chrome and Firefox. These automated checks were all performed in the same project session.
- [E28 reproduction](../research/FIVE_ENDINGS.md#reproduction) needs the native certificate streams and the original emitted modules. The independent graph verification is teacher-free. The [opening experiment](../research/OPENING_STRATEGIES.md#reproduction) also needs the pinned graph reference and the external experiment directory.

```powershell
$py = "$HOME\miniconda3\python.exe"
& $py -B tests/test_campaign.py
& $py -B tests/test_release.py
node tests/web_rules.mjs
node tests/search.mjs
node tests/history.mjs
& $py -B scripts/release.py
# With the confirmed notice and existing pinned build tools
& $py -B scripts/reproduce_release.py
```

### Source control and resources

The [repository](https://github.com/Pockenauer-AI/Morris) remains private. [Baseline](https://github.com/Pockenauer-AI/Morris/commit/842f6e1) → candidate lock `1e18f2c` → model selection `7813857` → public release `e8dcaf5` → proof and diagnostics `e021daa` → verification `bd62a9d`. Stable branches were merged into main by fast-forward. Private commits after deployment add tests, evidence, release tooling and reports. The final documentation tip is available from `git rev-parse main` and the owner's handoff. The deployment SHA remains separate.

[Resource ledger](../research/campaign/resources.json) · [hardware, accounting and limits](../HARDWARE_AND_STORAGE.md). AMD Ryzen 7 8845HS, 15,676 MiB OS-visible memory, local NVMe. CPU-only experiments reported 15,442.248 selected process seconds (4.29 CPU-hours), excluding uninstrumented work. Highest recorded process peak 938,573,824 B during native solution. Selected scratch 1,637,822,921 logical bytes including retained browser and tools. Free SSD 74.96 GiB initially and 72.58 GiB at the ledger reading. The ledger reports sampled peaks and logical file sizes. A system-wide maximum was not recorded.

Started at 18:53:19 UTC on 30 December 2026. Hard stop 23:53:19 UTC. The owner and the initial [official status check](https://developers.openai.com/codex/app-server/) at 18:54 UTC agreed on 40% remaining. The account exposed one 10,080-minute window. At the 23:22:25 UTC checkpoint (4 h 29 min 06 s elapsed) it showed 29% remaining, above the 20% research stop, 18% emergency threshold and 15% desired reserve. The largest observed interval between successful checks was under 12 minutes. Account changes can include concurrent work and reporting lag. Finalization began after the main evidence and publication checks passed. The owner handoff records the later end reading and elapsed time.

## 8. Milestone decisions

| Milestone | Status | Outcome or limit |
|---|---|---|
| M3 · References | Complete | Seven controls, validated turns, explicit censoring, seeded matches and permitted comparison only. |
| M4 · Sampling | Complete | Canonical, partitioned, witnessed and synthetic data. Original query-neighbor overlap disclosed. Stronger independent E27 panel reported separately. |
| M5 · Classical | Complete | Evaluated search, heuristics, history, timed controls and ablations. |
| M6 · Supervised pilot | Complete | Class baselines, learning curves, fitting cost, parity and quantized exports. |
| M7 · Policy and value | Complete | Set targets, distance learning, action choice and failure analysis. |
| M8 · Hybrid | Complete | Learned evaluation plus search won the comparison. Learned ordering underperformed. |
| M9 · Compression | Complete | Full-player measurements and smaller alternatives. INT4 reduced safety. |
| M10 · Exact component | Complete | Achieved a closed nine-sector proof and a separate finite opening policy. Full-game perfection remains open. |
| M11 · Practical strength | Complete | Tested opponent models, active learning and exact and approximate pressure. The standalone preference has mixed evidence. |
| M12 · Final evaluation | Complete | Fixed panels, swaps, uncertainty, equal-budget comparisons and a real loss. Human strength unmeasured. |
| M13 · Game | Complete | Bilingual public game, six calibrated levels, editor, studies and replay. |
| M14 · Delivery | Complete | Local worker, approval checks, public deployment, cross-browser parity and performance. |
| M15 · Research release | Partial | Report, records, approvals, publication and reproduction complete. No independent human release review under the original roadmap. Release automation uses an approved local command. |

The most promising follow-up is to reduce late-placement mistakes at the same time and byte limits, then test on a new prospectively separated panel. An independent review and a physical mobile pass are the next release checks. [Continuation and constraints](../NEXT_ACTIONS.md).
