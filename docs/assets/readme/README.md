# Morris AI figures

The [project overview](../../../README.md) uses original artwork and actual Chrome gameplay. [social.png](social.png) is a 1280 × 640 share image. All diagrams are self-contained SVGs. No external fonts, scripts, trackers or network resources are embedded in them.

| Asset | What it shows | Source |
|---|---|---|
| [Banner](hero.svg) and [social card](social.png) | A stylized legal board and a branching search motif. White plays d2–d3. | [Five-stone study](../../research/FIVE_ENDINGS.md) |
| [Desktop](master.jpg) and [mobile](mobile.jpg) | The same live game against Master in English and German after 19 complete turns. Black has selected g4. | [Replay](../../../tests/fixtures/master-loss.json) |
| [Analysis](study.jpg) and [research](research.jpg) | The long endgame hint and the research introduction | [Public site](https://morris-ai.pages.dev/) |
| [Architecture](architecture.svg) | Main worker decision path. The exact flying shortcut can return early. | [Player](../../../website/master.mjs) and [guard](../../../agents/guard.mjs) |
| [Player size](size.svg) | Four measurements of one release. Local Brotli and actual HTTPS sizes are separate. | [Production measurements](../../research/campaign/public-five.json) |
| [Benchmarks](benchmarks.svg) and [size frontier](frontier.svg) | Four frozen contenders. Uncompressed player size includes shared rules. The two panels measure different things. | [E14 decisions](../../research/campaign/e14.json) and [E15 matches](../../research/campaign/e15.json) |
| [Endgames](endgames.svg) | Mover-relative symmetry classes by material, excluding history | [Native enumeration](../../research/campaign/native-five.json) and [release verification](../../research/campaign/emitted.json) |

Screenshots use the [e8dcaf5 production release](https://2e46709d.morris-ai.pages.dev/) on Chrome, with reduced motion. A browser driver played Black from the empty board and verified White’s first ten moves against the recorded loss. The study uses the real editor, hint button and displayed result. Crops and JPEG encoding were applied during capture. The game uses [DM Sans](../../../website/fonts/dm-sans-OFL.txt) and [Fraunces](../../../website/fonts/fraunces-OFL.txt). See the [rights review](../../LICENSING.md).
