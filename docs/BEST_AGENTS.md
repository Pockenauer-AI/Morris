# Agent selection

**Play [Master](https://morris-ai.pages.dev/)** for the strongest validated standalone result. The release uses G12, a 44 → 12 → 3 ReLU value network with 579 parameters in 698 bytes, plus a bounded search, a small preference for positions where opposing replies are vulnerable, and the [exact movement endgames](research/FIVE_ENDINGS.md). G12 is the only approved learned asset in the repository. The website defaults to Master and plays locally in a worker. For a first game, try Beginner or Easy.

## What was selected

The [selection rule](../configs/contenders.json) was frozen at `1e18f2c`. Rank by match points, retain contenders within two percentage points, then minimize avoidable graph errors. [E14](research/campaign/e14.json) used 3,600 unseen families and [E15](research/campaign/e15.json) used 192 games per candidate. All finalists had a 120,000-node ceiling. Opponents in this first panel had smaller budgets. Components added after selection are reported separately.

| Frozen contender | Parameters | Weights B | Whole player B / Brotli B | Errors / 3,600 | W / D / L | Score | Median / p95 ms | Peak KiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Classical, reductions and 3v3 | 0 | 0 | 11,906 / 5,559 | 175 | 151 / 34 / 7 | 87.50% | 85 / 142 | 56,888 |
| Linear | 135 | 168 | 14,385 / 6,706 | 116 | 170 / 17 / 5 | 92.97% | 123 / 182 | 52,256 |
| A12 | 579 | 698 | 15,093 / 7,184 | 89 | 171 / 19 / 2 | 94.01% | 170 / 249 | 51,732 |
| **G12** | **579** | **698** | **15,093 / 7,185** | **67** | **171 / 20 / 1** | **94.27%** | **170 / 249** | **51,900** |

Minified trial player includes engine, rules, model/decoder as applicable, worker and levels. Brotli sums independently compressed files. No table payload. Latencies are E15 decisions on the research laptop, measured under concurrent local work. Peaks are E14 single Node processes including runtime. They do not measure browser memory. The smallest measured plain classical build was 9,104 B (4,411 Brotli). It is a useful size floor and did not play the final panel. The reduced classical build is the strongest tested classical finalist. **Linear** is the smallest learned player within the predeclared competitive band.

At equal raw size, A12 and G12 are close in match score. G12 preserves more game-theoretic outcomes on the position test. Linear is smaller and faster. The classical finalist is smaller and faster still. The G12 minus classical score difference was +6.77 percentage points (paired 95% interval +2.86 to +10.68). Its +1.30 and +0.26 point differences from Linear and A12 did not establish superiority. Score counts one for a win and half for a draw. A WDL error drops a graph win or turns a graph draw into a loss. A slower win costs progress separately.

## The public player

- [G12 bytes and provenance](../configs/release-model.json) · [worker entry](../website/master.mjs) · [public delivery](DEPLOYMENT.md) · [measurements after extension](research/campaign/qualification-five.json). Full raw size **23,200 B**, local gzip 11,512 B and Brotli 10,333 B. HTTPS measured 11,963 B. The same extended components with Linear would be 22,492 B or 9,823 B Brotli. That hypothetical build has no separate match rating.
- Quantized weights expand to 2,552 B for inference. Typed buffers measured 21,007 B after loading, 1,141,049 B after creating the player, 1,537,753 B after solving 3v3, and 6,786,997 B after larger sectors. The final buffer count was stable across three repetitions. Node heap used 8,107,312 B after final collection. Peak process RSS was 67,708 KiB. These categories overlap in process memory.
- Minifier attribution assigned 5,109 B to search including features, 1,311 B to the compact decoder and value routine, 942 B to the embedded encoded parameters, 2,583 B to shared rules and 10,709 B to the endgame and history modules combined. Module attributions omit wrappers and other shared costs. No external numerical runtime. The complete files determine size.
- In the current build, replaying altered continuations kept the 171 / 20 / 1 result, with 66 graph drops in 3,995 decisions. It converted 171 of 175 games where it reached a theoretical win. The [equal-budget confirmation](research/campaign/confirm.json) retained 61 / 114 / 17 over 192 games after extension, or 61.46% (57.03–65.89). Against the full graph reference with pressure on 16 fresh seat pairs, it drew 27 and lost 5.
- [A concrete loss](../tests/fixtures/master-loss.json) starts from the normal empty board and ends on turn 60. Load it in New game and inspect turn 21. White chose f4–g4, while d6–f6 held the graph draw. The same loss occurred in both public browsers. **Master is beatable.**
- The main limit is placement. Of 67 errors on the 3,600-board panel, 57 came during placement. The match timer can shorten searches on slow devices. Earlier histories can invalidate a graph outcome. Only the certified domain with stated history assumptions has a proof. A separate [finite opening study](research/OPENING_STRATEGIES.md) is private research and has no role in the public player.
- [E27](research/campaign/separation.json) used 1,200 new roots excluding the exact sectors and either direction of single-move overlap with prior data. Master made 11 errors, A12 15, Linear 21 and classical 30. The original [E14 neighbor audit](research/campaign/retrain.json) and this new cohort answer different questions. See the [full report](milestones/M3_M15_REPORT.md) for the limits.
- [E29](research/campaign/preference.json) tested the pressure bonus in isolation. Turning it off helped against a lower-budget G12. In direct play the two versions went 10/47/7 from Master's side. No consistent independent benefit is established. The original selection stays fixed.

## Choosing a difficulty

| Setting | German | Behavior |
|---|---|---|
| Beginner | Einstieg | Random play with a small preference for captures |
| Easy | Leicht | Mostly casual with some one-turn evaluation |
| Normal | Normal | One-turn evaluation throughout |
| Club | Verein | Search up to 700 nodes and five turns |
| Expert | Experte | Up to 10,000 nodes with selective reductions |
| Master | Meister | G12, up to 120,000 nodes and the independent endgame solver |

The browser applies soft time budgets. The highest search checks a 1,100 ms limit. Startup, exact work, messaging and animation can take additional time. [Adjacent levels](research/campaign/difficulty.json) separated in 32 seat-swapped games per pair. In [2,160 additional games](research/campaign/access.json), a simple control that captured, blocked obvious placement threats and played randomly otherwise won 227 of 240 against Beginner, 145 against Easy and 2 against Normal. Human difficulty is unmeasured.
