# Experiment registry

## E00 · Baseline

30 December 2026, revision 842f6e1, existing Release builds. Verified the 65 local M2B source digests including the private test fixture. Opening perft 5 reached 5,140,800 leaves. Ran test_rules (14), test_teacher (11), test_malom (7), test_malom_live (4). All passed. Local subprocess elapsed times 17.72, 0.82, 1.05 and 1.01 seconds. The latter requires the untracked live fixture. No claims of standalone agent strength follow.

## E01 · Portable rules and controls

Node 24.12, CPython 3.12.5. Run `node tests/web_rules.mjs`, `python -B tests/web_rules.py`, `python -B tests/test_controls.py` and `python -B experiments/controls.py --private-comparison`. Use the existing M1 native Release DLL and local teachers. Web perft 5 matched. Differential seed 148139, 6,000 artificial states, 156,175 complete turns and 160 games all matched M1, including literal history. The initial harness rejected a Python list versus tuple. Correcting the container type left the native values unchanged. Five control groups passed including budget failure, replay corruption, censorship and all ties.

Seed 4013 + pair offsets, empty start, both seats, std-match-v1, 600 ply cap, 20,000 permitted probes and 15 s per decision. Random split 1–1 with capture. Craft beat capture twice. WDL-only and Strong drew twice by clock. Strong and independent pressure drew twice by repetition. Pressure beat Craft twice by blockade. Private functional comparison against Strong drew once by clock and once by repetition. No other private records exported. The run took 1.56 s, 1.20 CPU s, peak process 93,175,808 bytes. Replayed all ten unrestricted games. These are smoke checks with one start. Pressure breaks Strong ties on draws using legal losing reply fraction, fast concessions and safe count. Standalone heuristic agents have no safety guarantee.

## E02 · F1 and measurement checks

[Design freeze](../configs/study.json) · [Receipt](research/campaign/e02.json). Bounded local runs use CPython 3.12.5 / NumPy 2.4.5 / psutil 7.2.2, M1 Release, the M2A egwy7 pin and Node 24.12. Run `python -B experiments/sample.py --pilot` and `python -B experiments/labels.py pilot`, then omit `--pilot` and use `dev`. Store files under the external data root in `experiment_artifacts/campaign`. Use `node tests/metrics.mjs` and `node experiments/metrics.mjs --controls <dev-roots.json>`.

Sampling seed 2017, 4,200 forward games from the start under random, capture and immediate-threat-aware policies. Four random 768-slot windows per sector across 25 sectors. Rejected 4,259 aliases. Deduplicated by lexicographically least mover and opponent masks over 16 maps with both reserves, packed low to high as 24/24/4/4. F1 uses ASCII `morris-f1-1009` followed by this eight-byte little-endian word. First eight SHA-256 bytes big-endian modulo 10,000, boundaries 8,000 and 9,000. Root split is independent of literal color, orientation and repetition history. Set labels may query neighboring splits for backups. Never use held-out successors as separate training inputs. Repeated opening prefixes are unavoidable in match trials.

275,672 unique families including 203,344 witnessed. Train 220,650, validation 27,562, sealed 27,460 with label sentinel −2. The 32.812 s run included setup, generation, deduplication, 248,212 retained labels and serialization, about 7,565 labels/s. Peak process 176,603,136 bytes. Validation action extraction took 2.00 s for 1,800 roots and 28,176 actions. 180 have one outcome-preserving action, 802 no child family in the training pool. Uniform legal expected harm 30.98%, worst mover 916/1,800, Strong 0. No claims of independent human frequencies. The position set mixes synthetic and forward samples. Keep raw labels and traces external.

## E03 · Standalone search

[Raw aggregates](research/campaign/e03.json). Run `node tests/search.mjs`. All 57 comparisons against plain minimax passed through depth 2–3. The clock test exposed a signed zero at the API boundary. Normalized it and retained the test. The browser and Node share the same source. Quiescence stand pat is an estimate. Literal reversible history determines repetition. Reuse transposition scores only with empty reversible history, store an ordering hint otherwise.

Run `python -B experiments/runbench.py initial`, then `timed --limit 450` and `fixed --limit 450`. Validation only. Each smaller set takes every fourth root. Native JavaScript on Node 24.12, same laptop, one search thread. At 1,800 nodes avoidable harm fell from 116/1,800 plain to 108 with ordering and 100 with caching and principal variation search. One-ply greedy missed 187. Symmetry hashing missed 101. One and two capture extensions each missed 116. At 9,000 nodes with two extensions 96 misses and 432/578 shortest winning choices. At 36,000 nodes 17/450 errors without extensions vs 18 with. Simple search p95 71.29 ms at this budget. The 7 ms target comparison gave 24, 23 and 24 misses for normal, symmetry and uncached. No persuasive symmetry benefit. Timed runs can overshoot between clock checks.

The original JS rules and search measured 13,629 source bytes before tier tuning, 5,639 bytes gzip separately. No parameters or weights. Typed arrays 1,051,264 bytes, initial Node peak RSS 59,408 KiB including evaluation data. These are development sizes. Measure the complete worker and all support files separately at release.

## E04–E05 · Supervised and hybrid pilots

[Learning curves, file hashes, direct play and hybrids](research/campaign/e04.json) · [equal-time confirmation](research/campaign/e05.json). First run `python -B tests/test_learning.py` and `python -B experiments/labels.py policy`. Run `python -B training/learn.py` with `pilot`, `value` and `policy` separately. Then `node tests/models.mjs <campaign-dir> linear v24 v64 vd64 p0 p24 p64`. Run `python -B experiments/runbench.py` for `direct`, `hybrid`, `timed-hybrid --limit 450` and `sustained --limit 450`. Existing NumPy CPU BLAS, one thread. The installed PyTorch reported no CUDA. No GPU or new ML framework was needed.

F1 value-only inputs were 44 symmetry-invariant mover-relative features, including line patterns, reserves, mobility and live threats. Trained on 220,650 unique roots with 27,562 validation rows. Class prior accuracy 53.10% and balanced 33.33%. The 135 parameter linear net achieved 82.08% and 79.70%. ReLU v24 with 1,155 parameters achieved 87.08% and 85.66%. Two hidden layers (64 and 32) reached 87.60% and 86.23%. A fourth, decisive-only log-distance output gave 87.65% and 86.35%, with distance MAE 4.58 turns. Validation cross entropy selected epochs. Total value run 20.80 s and 216,576,000 peak process bytes.

Policy training used 20,000 training roots with 307,225 actions, each a 44-feature root and action description. Target probability is 25% uniform on the WDL set plus 75% uniform on the full Strong set. A separate validation pass tested 1,800 roots. The 4,465 parameter p64 retained WDL in 91.56% of decisions before deployment transformations. Policy extraction took 34.05 s, fitting and export 13.08 s. Checked gradients and tiny-set overfit. All 6,806 action feature invariance checks passed. The float32 JS decoder matched the 128 saved validation vectors per model within 0.000006. Per-output signed int8 weights and FP32 bias and scales, expanded for JS inference, reduced v24 from 4,634 to 1,358 bytes. Quantization changed decisions. Direct v24 successor harm went from 106 to 101, p64 from 152 to 150 and distance-aware vd64 from 94 to 99. These direct comparisons resolve material and blockade before ranking.

At 1,800 nodes on 1,800 validation roots, classical search lost outcome on 100, linear 84, v24 70, half classical / half v24 78, learned p0 ordering 108, p24 ordering 105 and blended evaluation plus learned ordering 78. The v24 hybrid worsened two wins all the way to losses versus one for classical. On the 802 roots without a training-family child the corresponding classical, linear and v24 harm counts were 40, 33 and 34. Direct value successor moves can benefit from training-family children on other roots. At 25 ms per move on every fourth validation row, classical missed 15/450, linear 9, v24 8, v64 13, vd64 15 and the blend 9. Of 48 unique choices, linear got 42 and v24 got 41. The fixed-time differences are small. Test paired gameplay before release. No Malom supervision or joint policy/value network training.

## E06 · Independent exact subsystem

[Proof, representation comparison, reproduction](research/COMPACT_THREE.md) · [machine receipt](research/campaign/e06.json). On 474 F1 development 3v3 classes selected with seed 3017, all 24 draws in this partition, 120 longest losses, 300 longest nontrivial wins and 30 immediate wins, both classical and v24 at 12,000 nodes dropped WDL 16 times. They made 333 and 332 distance-optimal choices. The reconstructed solver attained 474/474 on both, with p95 below 0.02 ms after initialization. This stress distribution is artificial. On the regular 1,800 validation roots, classical, v24 and v24 with this component lost WDL 99, 47 and 47 times at 12,000 nodes. Optimal distance choices were 1,534, 1,594 and 1,599. Much less effect on mixed play. Include on the strongest level if browser initialization and cancellation pass. Runs overlapped a separate single-threaded pipeline part of the time. Compare fixed decisions here, and repeat user-facing latency in isolation.

## E07 · Targeted active learning

[Run, hashes, learning curves and validation](research/campaign/e07.json). Errors at 1,800 nodes with v24 clustered in placement (53/70). On the separate 20,000 training policy roots at 600 nodes, v24 made 956 outcome errors, including 615 placements, 516 positions offering captures, 444 unique defenses or conversions and eight wins turned into losses. Expand around both failed and safe moves and other alternatives. Seed 3221. Use distinct initial families for the two generation pools. Reject F1 duplicates, transpositions and incompatible splits before labeling. Only new training roots with split 0 enter the WDL fit. Retain 1,200 independent relatives with split 1 for evaluation. This targets the neighborhood of tactical difficulties. It cannot identify a unique cause of all errors.

171,689 additional egwy7 labels in 50.84 s, 278,437,888 peak bytes. Refit on 392,339 with the original 27,562 validation rows for epoch choice, same optimization and seed 3001. 18.66 s, 259,121,152 peak bytes. Int8 a24 reduced WDL errors at 1,800 nodes from 70 to 64 and 88 to 85 on the original and new validation boards respectively, though unique correct on the latter fell from 196 to 193. Wider a40 scored 60 and 88. At a fixed 18 ms on every fourth original validation row, classical, linear, v24, retrained linear, a12, a24 and a40 made 17, 9, 12, 12, 10, 10 and 17 errors. No reliable improvement claimed at equal time. The original validation 'separated' flag concerns the original training pool. Use the union of both pools for final overlap reporting. No final evaluation data used.

Run `python -B experiments/runbench.py mine --file policy` then `python -B experiments/active.py`, `python -B training/refine.py` and `node tests/models.mjs <campaign-dir> al a12 a24 a40`. Float export deviations were under 0.000004, quantized deviations were larger. Run the bench plans `active --file related`, `active`, `active-time --limit 450`. `python -B experiments/openings.py dev` generated 16 separate drawn opening families. Fixed seed 4013, lengths 4 through 11, both boards witnessed by legal sequences and exact WDL drawn at the starting root for each pairing.

## E08 · Practical draws and paired development games

[Receipt](research/campaign/e08.json). At be84d84 run `python -B experiments/pairs.py check`, `python -B experiments/judge.py check` then use `screen --jobs 2` for play and `screen` for judging. Check ran 32 games. Screen used the first 12 E07 openings, both seats against uniform, capture, depth-one evaluation, shallow 450 nodes, noisy 3,800 nodes, earlier direct p64, 28,000-node classical and prior v24 at 9,000. Stable seeds derived from the opening ID and opponent. These were development choices. The play process opens only local standalone code, the specified weights, configuration and prefixes. A separate process verified each full replay with the native match ABI, then looked up every position in egwy7. Each paired opening is one bootstrap unit including all opponents, 10,000 resamples, seed 6011. A lack of observed variation is weak evidence with 12 clusters.

| Agent at 6,000 nodes | W / D / L | Score | WDL harm / moves | Wins after a theoretical winning turn |
|---|---:|---:|---:|---:|
| Classical | 120 / 34 / 38 | 71.35% | 225 / 4,121 | 120 / 134 |
| Linear | 147 / 26 / 19 | 83.33% | 130 / 3,969 | 147 / 157 |
| v24 | 153 / 30 / 9 | 87.50% | 97 / 3,791 | 153 / 157 |
| a12 | 157 / 26 / 9 | 88.54% | 77 / 3,733 | 157 / 163 |
| a24 | 154 / 28 / 10 | 87.50% | 98 / 3,939 | 154 / 166 |

All learned contenders also had E06. The a12 minus v24 score interval spans −1.56 to +3.91 percentage points. No truncations. The combination of size, harm and practical play favors a12 for further study. Baseline comparisons here confound model and endgame availability. Mixed games repeatedly revisit common prefixes, so do not treat turns as independent.

Run `python -B tests/test_pressure.py` then `python -B experiments/pressure.py pilot` and `python -B experiments/pressure.py dev`. Seed 3413. The independent graph control returns only shortest winning or longest losing moves in decisive states. At draws it ranks the entire exact safe set. Compare neutral seeded safe selection, losing reply fraction, weighted immediate mistakes and bounded two-decision pressure. The model puts 10% on uniform, 25% on capture preference and 65% on a softmax of static move appeal. For the last method add a continuation on the two most likely correct replies. For each of these maximize immediate weighted hazard over all safe responses. Ignore unexpanded replies beyond their immediate effect. Exact WDL still governs all of our choices. This control uses the local egwy7 teacher and cannot run in the standalone client.

Sample 64 witnessed placement and 64 witnessed movement roots, drawn and with 2–10 outcome-preserving actions. Seven distinct fixed proxy decisions per root, no match history. Score a success when the reply gives up graph WDL by its first or second decision. After a correct first reply all four methods use the same second-action rule. Counts in order were 81/176, 145/252, 152/261, 150/277 out of 896 first/within-two decisions. The last method improved the within-two rate by 11.27 points over neutral, opening-cluster bootstrap 95% interval +7.48 to +15.40. Against 2,400-node search alone this went from 10/128 to 20/128. Opponent probabilities are assumptions and success here is an opportunity, not a match win or human error probability. No reinforcement learning or private comparison signals were needed.

## E09 · How far to compress

[Receipt](research/campaign/e09.json). Run `python -B training/four.py`, `node tests/compact.mjs <campaign-dir>`, and bench plans `four` and `integer --limit 450`. Per-output signed 4-bit weight quantization with 32-bit biases and scales. Test ordinary rounding and optional train-only mean correction on 8,192 rows, seed 3581. A separate generic unpacker matched the compact decoder on 29,976 scores per model. The alternative integer first dot product also matched at the final rounded score on these cases. There is no global numerical bound from this test. Hidden layers and softmax remain floating point.

| Model | 8-bit bytes | 4-bit bytes | Validation harm at 1,800 nodes, 8 / 4 / corrected 4 bits |
|---|---:|---:|---:|
| Linear | 168 | 102 | 84 / 127 / 126 |
| v24 | 1,358 | 794 | 70 / 73 / 82 |
| a12 | 698 | 416 | 74 / 82 / 84 |
| a24 | 1,358 | 794 | 64 / 111 / 76 |

The smaller decoder matched all earlier 8-bit actions. At 4,200 nodes every a12 and a24 action also matched between generic, unrolled and integer-input paths. Laptop throughput varied greatly between runs. On a12 the three measured throughputs were 776,021, 795,771 and 799,790 nodes/s. The corresponding a24 values were 598,051, 512,392 and 352,144. Retain the simpler 8-bit format for safety and total bytes, including decode logic. Expanding the training set or moving to a much larger runtime is difficult to justify given the 4-bit losses, E05 cost trend and the results for small 8-bit models.

## E10 · Selective search and standalone pressure

[Receipt](research/campaign/e10.json). At 9889b3f run `node tests/search.mjs`, `node tests/practical.mjs`, `python -B tests/test_pairs.py`. Benchmark plans `refine` and `stress --limit 450`, each a12 int8 at 6,000 nodes (full development set) and 22,500 (every fourth). Before scaling, a synthetic low-material placement at 000003/000008/22/w exposed the missing hand case in a new leaf shortcut. A win at depth one scored 312. The corrected leaf checks the **total** first and scores 29,999. All 80 comparisons with plain minimax passed. During the paired pilot a variable shared with an opponent loop caused a contender name mismatch. The decoder rejected p64 as a WDL net before any duelcheck games ran. Renamed the variable, verify the model identity and SHA-256, added a regression and ran 24 new games as dueltest. E08 used its own original contender name and generic decoder. No E08 results used this new path.

| Test | 6k errors / 1,800 | 22.5k errors / 450 | Unique defenses or conversions correct / 180 at 6k |
|---|---:|---:|---:|
| Plain a12 | 66 | 9 | 151 |
| Plus exact E06 | 65 | 9 | 151 |
| Plus narrow window, retry failures | 61 | 5 | 151 |
| Conservative late reduction | 56 | 6 | 151 |
| Earlier and larger reduction | 55 | 10 | 148 |
| Structural threats bonus | 61 | 9 | 151 |
| Two-turn pressure alone | 60 | 8 | 149 |
| Conservative reduction and pressure | 57 | 6 | 152 |

Except for plain, rows use the E06 solver. Test each addition separately unless stated. Conservative late move reduction skips one level on late quiet moves below the root, restores full depth on a fail-high. Of 366,849 reductions, 33,549 were reopened. The more aggressive alternative reduced some moves two levels and changed one forced win into a loss. Neither selective approach is sound as a proof algorithm. The approximate pressure bonus evaluates replies with the tiny network, downweights non-captures where a capture exists and favors opportunities for opponent mistakes. Charge every visited child and reply, and abandon the bonus if it would consume more than 16% of the budget. It is not the exact ranking of E08. All these differences warrant paired play and fresh held-out evaluation.

## E11 · Tougher play and component ablation

[Receipt](research/campaign/e11.json). Run `python -B experiments/pairs.py duel --jobs 2 --seconds 600` at 9889b3f followed by `python -B experiments/judge.py duel`. Fixed 12,000 nodes, 16 development openings in both seats against noisy, deeper and earlier from E08. 960 completed games, 885.05 CPU seconds in Node plus 7.5 for native replay and offline scoring. No censored games.

| Model and components | W / D / L | Harm / moves | Wins after a theoretical win |
|---|---:|---:|---:|
| Classical | 30 / 33 / 33 | 131 / 2,885 | 30 / 50 |
| Classical with solver | 33 / 32 / 31 | 109 / 2,762 | 33 / 47 |
| a12 | 52 / 32 / 12 | 73 / 2,643 | 52 / 65 |
| a12 with solver | 54 / 31 / 11 | 66 / 2,588 | 54 / 67 |
| a12 with solver and late reductions | 55 / 31 / 10 | 63 / 2,487 | 55 / 66 |
| a12 with solver and larger reductions | 58 / 28 / 10 | 61 / 2,480 | 58 / 66 |
| a12 with solver and 20-point pressure | 52 / 30 / 14 | 83 / 2,595 | 52 / 66 |
| a12 with solver, conservative reductions and 35-point pressure | 58 / 32 / 6 | 58 / 2,524 | 58 / 68 |
| a24 with solver and reductions | 56 / 31 / 9 | 51 / 2,223 | 56 / 64 |
| Linear with solver and reductions | 42 / 30 / 24 | 82 / 2,703 | 42 / 51 |

The combination led practical score here. Its paired advantage over classical with solver was 26.04 points, percentile interval +14.06 to +37.50. Its advantage over a12 with solver was 4.69 points with an interval of −0.52 to +10.42. Solver increments were +2.60 points for classical and +1.56 points for a12, with both intervals crossing zero. This supports a compact hybrid, while uncertainty remains about fine distinctions. A12 with pressure alone deteriorated. These overlapping developmental trials do not count as a fresh test.

## E12 · Testing the play distribution

[Measurements](research/campaign/e12.json). Run `python -B experiments/practice.py --small` before `python -B experiments/practice.py`. Original games use varying opening lengths and a mixture of small standalone search, direct successor play and lapses (seed 3823). The 180-turn collection cutoff simply ends sampling. The M1 ABI validates each complete path. Seed 3833 controls alternatives on early histories and development sampling. Every fifth game supplies validation candidates only. Deduplicate against the previous collections and development openings. Reject families outside the assigned F1 partition before label extraction. No private teacher use. This is supervised learning with additional trajectory sampling.

4,096 games, 236,695 turns and 42,892,836 counted nodes, producing 250,281 further training families and 1,800 witnessed development positions. The outer run including play took 94.39 s. Then `python -B training/practice.py` trained five variants on the 642,620 combined training roots. The original 27,562 validation rows selected epochs. Additional features describe pair overlap, accessible holes, mill exits and blockers. A new invariance test caught the intermediate feature counting the last line instead of shared stones. 00001b/00aa00/00/w and 0000b1/00aa00/00/w must each have two shared stones. Fixed before fitting and tested all 16 maps. Also corrected a diagnostic that read column 44 as a label on 64-feature vectors. All exported float logit errors were below 0.000006. The integer first layer changed one rounded s24 score in 29,976, so use the floating expansion of quantized weights. Training 36.45 s, 549,625,856 peak bytes.

Run `node tests/models.mjs <campaign-dir> g8 g12 g24 s12 s24` and `node tests/compact.mjs <campaign-dir> --extended`. Compare `practice --file practice`, `practice`, `practice-time --file practice --limit 450` via runbench.py. All used E06 and conservative reductions. The additional 20 features helped classification. Accuracy peaked at 87.70% for s24. Time per leaf matters.

| Net | Bytes | 3,200-node errors on 1,800 new / original boards | 24 ms errors / 450 new boards |
|---|---:|---:|---:|
| a12 | 698 | 61 / 64 | 8 |
| a24 | 1,358 | 62 / 63 | 11 |
| g8 | 478 | 62 / 70 | 13 |
| g12 | 698 | 58 / 62 | 9 |
| g24 | 1,358 | 61 / 54 | 11 |
| s12 | 938 | 53 / 62 | 9 |
| s24 | 1,838 | 52 / 55 | 10 |

The fixed-time comparison does not establish a clear improvement. Continue with tough paired games. Preleague verified twelve runs of the new panel and its offline replay before scaling.

## E13 · Development league and selection lock

[Receipt](research/campaign/e13.json). At 1e18f2c, run `python -B experiments/pairs.py league --jobs 3 --seconds 750` followed by `python -B experiments/judge.py league`. Seed 4013, 16 development openings with both seats against the 28k classical player, 9k v24 and a 30k v24 peer with the E06 solver and reductions. Same opening clusters as E11. At 30k nodes the 864 games used 1,991.267 Node CPU seconds. No censored games.

| Candidate | W / D / L | Score | WDL harm / moves |
|---|---:|---:|---:|
| Original classical | 20 / 39 / 37 | 41.15% | 113 / 2,906 |
| Classical, solver and reductions | 18 / 47 / 31 | 43.23% | 93 / 2,853 |
| Linear with pressure | 30 / 35 / 31 | 49.48% | 91 / 2,782 |
| a12 with pressure | 44 / 40 / 12 | 66.67% | 54 / 2,531 |
| a12 with pressure and narrow window | 44 / 40 / 12 | 66.67% | 45 / 2,515 |
| g12 with pressure | 44 / 44 / 8 | 68.75% | 56 / 2,750 |
| g24 with pressure | 33 / 47 / 16 | 58.85% | 65 / 2,874 |
| s12 with pressure | 44 / 40 / 12 | 66.67% | 59 / 2,595 |
| s24 with pressure | 38 / 48 / 10 | 64.58% | 73 / 2,665 |

All pressure rows include solver and conservative reductions. At +25.52 percentage points versus improved classical, g12's paired interval was +11.46 to +37.50. The small differences among leading models are uncertain. Test the identical 698-byte architectures a12 and g12 with the same search settings to isolate the training change. Retain the 168-byte linear and improved classical controls.

With `experiments/runbench.py scale-g12 --file practice --limit 180` and `scale-a12`, both 120k-node contenders avoided all graph harm on this small development sample. Doubling g12 cost produced one error. A search horizon and selective pruning can change a decision in either direction. The final budget is 120k per decision for every contender. [Precommitted selection, digests and diagnostics](../configs/contenders.json). The Node runner saw only position strings, search configuration and its assigned weights during the 50-position rehearsal. Full results use fresh F1 test data.

## E14 · Blind decisions and size

[Measurements](research/campaign/e14.json). Finalists frozen at 1e18f2c. Run `python -B experiments/openings.py final` then `python -B experiments/labels.py final` then `python -B experiments/holdout.py blind --jobs 3 --seconds 2200`. A trial used `rehearse` on 50 development boards. Each isolated Node player receives position strings, search configuration and optionally its own pinned model. The value probe is diagnostic and outside the search budget. The label scorer checks the complete action list and graph backup after all four players finish. Use `python -B experiments/compare.py --positions-only` to audit digests and compute intervals. The label pass used 54,827 actions and 7.73 s. Node CPU totaled 2,143.77 s. The largest decision-process resident peak was 56,888 KiB.

All 3,600 positions are distinct F1 test families. Seed 2002. None appears in the 642,620 combined training roots. There are 2,400 witnessed roots and 1,200 constructed setups. The successor diagnostic excludes roots with any one-turn child in that training pool. Use mover perspective and graph ranks without arbitrary prior clock or history.

| Player, 120k nodes | Errors | W→D / W→L / D→L | Witness errors | Setup errors | Correct unique / 361 | Correct WDL and distance / 3,600 | Errors on 1,544 separated roots |
|---|---:|---:|---:|---:|---:|---:|---:|
| Improved classical | 175 | 86 / 0 / 89 | 112 | 63 | 283 | 3,194 | 68 |
| Linear | 116 | 61 / 0 / 55 | 75 | 41 | 311 | 3,260 | 50 |
| a12 | 89 | 48 / 0 / 41 | 53 | 36 | 316 | 3,282 | 42 |
| g12 | 67 | 35 / 0 / 32 | 39 | 28 | 327 | 3,293 | 31 |

All have conservative reductions and the exact reconstruction. Learned rows also use approximate pressure. The 550 losses have no worse WDL action. There were 1,123 theoretical wins and 1,927 draws. The g12 errors include 57/1,154 placements, 10/2,113 slides and 0/333 flights. This finite zero is distinct from the exhaustive E06 certificate. Shorten winning ranks, maximize losing ranks, and give all preserved draws credit in the distance column.

For uncertainty, sample 1,740 game clusters and 25 artificial material groups independently with replacement within strata, preserving their 2:1 mixture and paired choices. Seed 6011, 10,000 resamples. G12 error rate 1.86% (95% percentile interval 1.32–2.45). Its advantage was 3.00 percentage points (2.27–3.78) over improved classical and 0.61 points (0.25–0.98) over a12. The strata and trajectory mixture limit generalization. Classification accuracy / balanced recall was 82.33% / 78.39% linear, 86.47% / 85.17% a12 and 86.14% / 84.60% g12. Better root classification did not guarantee better move choice.

Run `node experiments/footprint.mjs <campaign-dir>`. It builds each player entirely in memory and discards the programs. The shared rules chunk is charged in full, together with the complete multi-level worker, decoder, endgame reconstruction, any Base64 and the content-hashed dependency names. No JS runtime library or historical data file is required. Independent gzip level 9 and Brotli settings are estimates of transfer savings. Actual HTTPS measurements are separate.

| Program | Parameters | Model B | Complete B | gzip B | Brotli B | Node p50 / p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Original classical (E13 only) | 0 | 0 | 9,104 | 4,883 | 4,411 | — |
| Improved classical | 0 | 0 | 11,906 | 6,150 | 5,559 | 116 / 169 |
| Linear | 135 | 168 | 14,385 | 7,420 | 6,706 | 136 / 182 |
| a12 | 579 | 698 | 15,093 | 8,055 | 7,184 | 200 / 256 |
| g12 | 579 | 698 | 15,093 | 8,054 | 7,185 | 200 / 256 |

Classical rows compile out the neural path. Intermediate site 6ba506e kept the code path with empty weights, so it actually served 14,122 B in its two JS files. Timings are under concurrent CPU load. One byte of compressed difference should not guide model selection. The complete decision comparison also measures the cost of pressure, not just changing the evaluator.

## E15 · Frozen practical selection and stress test

[Game aggregates and selection](research/campaign/e15.json) · [stress](research/campaign/stress.json). Run `python -B experiments/pairs.py final --jobs 3 --seconds 2250`, `python -B experiments/judge.py final` and `python -B experiments/compare.py`. Each of the four locked contenders played both colors from 32 new, independently sampled F1 test opening families with graph value draw. Prefix lengths 4–11 completed turns, seed 4027. Played against three previously withheld software opponents, one deliberately fallible. Search implementations overlap. This measures results against these controls, not people or three independent code bases. Use 120,000 nodes, depth cap 16 for contenders. Preserve the opening prefix in M1 adjudication and use the exact reader only outside the standalone play process.

| Player | Wins / draws / losses | Points and 95% interval | WDL harm / moves | Won after seeing a graph win | Games without any WDL harm | Node p50 / p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Improved classical | 151 / 34 / 7 | 87.50% (84.11–90.89) | 154 / 4,845 | 151 / 166 | 90 | 85 / 142 |
| Linear | 170 / 17 / 5 | 92.97% (89.06–96.35) | 102 / 4,153 | 170 / 176 | 115 | 123 / 182 |
| A12 | 171 / 19 / 2 | 94.01% (91.41–96.35) | 70 / 3,838 | 171 / 179 | 139 | 170 / 249 |
| G12 | 171 / 20 / 1 | 94.27% (91.93–96.35) | 66 / 4,006 | 171 / 175 | 148 | 170 / 249 |

Across 768 games, 2,088.781 Node CPU seconds and peak 61,512 KiB per player process. No game reached the 600-turn cap. Score one per win and half per draw. Paired opening bootstrap with 10,000 resamples, seed 6011. G12's score gain over classical was 6.77 percentage points (2.86–10.68). Gains of 1.30 and 0.26 over linear and A12 were inconclusive. Apply the precommitted 2-point band then minimize E14 harm. G12 won the selection. The E14 and E15 samples participated in selection, so E18 provides a separate check.

G12 scored 89/7/0 as White and 82/13/1 as Black. Against 1,700-node search it scored 55/9/0, against 8,500-node search with 10% lapses 60/3/1, and against 4,800-node positional traps 56/8/0. Of 1,867 drawn turns, 33 slipped to losses. In 149 of 172 games with a drawn decision G12 never lost a draw. It also relinquished 33 wins, one directly to loss. Conversion counts the final result once per game with a winning decision available, even if the player lost and later recovered that advantage. The distribution of later decisions depends on play.

Two mistakes verified with the exact reader illustrate the limitation. At `002280/000060/67/b` Black chose d6 instead of the only drawing move b4, leaving a forced loss in 60. At `062050/c00c04/44/w` White played b6, turning a win into a loss. Placing at e5 and taking f6 wins in 37. The latter game was eventually won after further mistakes.

Run `python -B experiments/fortress.py --trial` then `python -B experiments/fortress.py`. The selected standalone agent drew 12 and lost 4 against a WDL-preserving opponent that prioritizes decisive progress and pressures drawn replies. First eight final openings, both seats, 410 G12 decisions, five draw concessions among 329 drawn decisions. The graph and actual clock disagreed in one case. A drop in `25125c/524522/00/b` at quiet count 13 gave the opponent a graph win in 74 but the clock saved a draw. The control accessed egwy7 in a separate process. This diagnostic overlaps the selection openings.

## E16 · Extending the exact component

[3–4 closure proof and reconstruction instructions](research/CLOSED_ENDINGS.md) · [replay check](research/campaign/overlay.json). Run `node experiments/shadow.mjs <campaign-dir>` after E15. Retain every original move of optimal rank. Otherwise, when the guard applies, choose a rank-optimal legal turn. Skip the four-stone guard on duplicated histories or a decisive distance beyond the remaining quiet clock. The proof covers positions independent of the match history. All 3,600 E14, 4,006 E15 and 410 stress choices remained identical. The guard supplied an additional graph certificate on 266, 186 and zero of these decisions respectively. The 3–4 player is 19,026 B, 9,767 gzip, 8,739 Brotli. This costs 3,933 raw bytes over E14. Rebuild E14 footprints at 7813857. From abe6a65, `experiments/footprint.mjs` records the extended versions in a distinct file.

## E17 · Difficulty calibration

[Receipts](research/campaign/difficulty.json). Seed 4253 with the 16 development openings from seed 4013, colors swapped, independent M1 replays. The initial Easy beat a capture-first control 31 times in 32 games. Lowering its planning frequency to one in four turns gave 19 wins and 13 losses against the same control. Final adjacent contrasts, from the stronger side, were Easy over Beginner 28/0/4, Normal over Easy 32/0/0, Club over Normal 26/4/2, Expert over Club 21/6/5 and Master over Expert 25/7/0. This supports retaining six distinct levels. Difficulty for individual people has not been measured. The first two pilots and temporary classical Master are historical. Reproduce the final comparisons using `python -B experiments/levels.py steps3` and `python -B experiments/levels.py champion`. The browser uses new random seeds for casual play.

## E18 · Equal-budget confirmation

[Receipt](research/campaign/confirm.json). At ef9d8ee, run `python -B experiments/openings.py audit`, `python -B experiments/confirm.py --trial --jobs 3` and `python -B experiments/confirm.py --jobs 3`. The six smoke games are repeated in the full run and counted once. Seed 4639, 32 new drawn F1 test families checked against the data collections and older opening panels. Every player uses 120k nodes without a time cutoff. The released E16 player has the extra endgame check. Opponents are frozen E14 builds. No model selection or tuning here.

| Rival | G12 White | G12 Black | Total W / D / L | Score (95%) | Harm / decisions | Conversion |
|---|---:|---:|---:|---:|---:|---:|
| Classical | 16 / 16 / 0 | 11 / 20 / 1 | 27 / 36 / 1 | 70.31% (64.84–75.78) | 28 / 1,948 | 27 / 33 |
| Linear | 10 / 20 / 2 | 12 / 16 / 4 | 22 / 36 / 6 | 62.50% (54.69–70.31) | 26 / 1,923 | 22 / 24 |
| A12 | 8 / 20 / 4 | 4 / 22 / 6 | 12 / 42 / 10 | 51.56% (44.53–58.59) | 34 / 1,946 | 12 / 20 |

Overall 61 wins, 114 draws, 17 losses, no censors. Paired opening score 61.46% (57.03–65.89). 88 graph errors including 59 losses of draws among 4,347 drawn decisions. G12 converted 61 of 77 opportunities. Three Node processes totaled 1,586.079 CPU seconds, individually up to 63,088 KiB resident. Median search 151–156 ms across panels, p95 225–234 ms. Equal node ceilings differ from equal elapsed time. The difference against A12 is unresolved.

## E19 · Hard cases, size and live memory

[Receipt](research/campaign/precision.json) · [first G12 live measurements](research/campaign/production.json). Run `node experiments/edge.mjs <campaign-dir>`, `node --expose-gc experiments/retained.mjs <campaign-dir>` and `node experiments/footprint.mjs <campaign-dir>`. Use the independent ranks to select all longest mixed endings and all decisive 4v4 setups. No learning. Count one decision per nonterminal symmetry representative.

The original 120k G12 including E06 missed 231 of 304 longest 3v4 wins. On `000013/080c80/00/w`, g4–d7 draws while a7–b4 wins in 33. G12 resisted suboptimally in 12 of 33 longest 4v3 losses and missed nine of 182 decisive playable 4v4 outcomes. Six blocked 4v4 roots were excluded. E16 restored all 240 outcome errors and 12 other distance errors on 519 decisions. This is a deliberately difficult subset, not a population error rate. The extended check left the ordinary E14–15 samples unchanged.

Node 24.12, forced collections after each stage. The 1,051,264 B search buffers, 65,648 B pressure buffers, 2,552 B expanded net and other arrays increased ArrayBuffer use from 18,959 to 1,139,001 B. The 3v3 solution took it to 1,535,705 B. With the larger component it stabilized at 6,784,949 B through three repeated series. At the end, JS heap used 5,371,136 B and process peak was 60,236 KiB including Node. These are local runtime measurements, not a claim about a browser tab's total memory. See the production receipt for offline verification, initialization, timings and measured HTTPS bodies.
