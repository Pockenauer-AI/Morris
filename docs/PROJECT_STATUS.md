# Project status

**[Play Morris](https://morris-ai.pages.dev/) · [Deutsch](https://morris-ai.pages.dev/?lang=de) · [Research report](milestones/M3_M15_REPORT.md) · [Agent comparisons](BEST_AGENTS.md) · [Deployment](DEPLOYMENT.md)**

31 December 2026. [M15.1](milestones/M15_1_REPORT.md) made the source and research public and linked them from the game. M0–M2B remain the foundation. The M3–M15 campaign delivered the playable game, learned search, independent endgames, experiments and launch. M3–M14 are complete within the commissioned scope. M15 is partial because a separate human release review remains outstanding under the roadmap. The owner explicitly authorized this publication, the public disclosure and the selected eligible model.

| Question | Current answer |
|---|---|
| What is live? | Cloudflare Pages Free, `484439c2811709c4be126899dd4dcdce5998450b` from public main. [Version-specific link](https://22ad0295.morris-ai.pages.dev/). Watch AI supports adjustable timing and single turns. |
| Which agent? | Master. G12 with 579 parameters, 698 bytes of weights and 23,200 bytes for the entire player before transfer. No inference backend or teacher access. Linear is the smallest competitive learned finalist. |
| How strong? | At equal budgets 61 wins, 114 draws and 17 losses in 192 games against the other three finalists. On the lower-budget proxy panel 171/20/1. Neither panel measures human strength. |
| Can it lose? | Yes. Load [this game](../tests/fixtures/master-loss.json) in New game and inspect turn 21. The highest remaining error rate is in placement. |
| What is exact? | [Nine material pairs](research/FIVE_ENDINGS.md) with no reserves and three through five stones per side. All 61,612,215 symmetry classes checked. Perfect match policy from a fresh history. Other histories and the opening have narrower evidence. |
| Is the game usable? | Chrome and Firefox tested over public HTTPS, with complete games and 43 offline decisions each. English and German, six difficulties, solo, local two-player and computer matches. The owner-reported Wörgl rendering error is fixed and covered by both language checks. |
| How are updates published? | One explicitly invoked local release command validates clean main, pushes to [public GitHub](https://github.com/Pockenauer-AI/Morris), uploads the approved files only and verifies production. Pushing research changes alone does not publish. |

## Repository checkpoints

The shared integration branch is `main` on the public origin. We retained the local milestone branches for provenance. Only `main` was pushed. The working game first reached Pages from `feature/website` via main, the first G12 release came from `release/production`, and the five-stone solver came from `research/five-stone-proof`. M15.1 merged `release/m15-1-showcase`, `feature/site-github` and `docs/m15-1-handoff`.

- Research branches under `research/` include `reference-agents`, `benchmark-pipeline`, `classical-search`, `learned-agents`, `compression`, `exact-strategy`, `practical-play`, `search-refinement`, `play-distribution`, `qualification`, `closed-endings`, `five-stone-proof`, `opening-audit`, `opening-matches` and `separate-validation`.
- Product and reporting branches are `feature/website`, `feature/study-board`, `release/production`, `release/manifest-checks` and `docs/campaign`.
- Use `git branch --no-merged main` to check for unmerged work, and `git rev-parse main origin/main` after fetching to compare the tips. The published revision stays pinned until an approved website release.

## Durable evidence

[Registry E00–E29](EXPERIMENT_REGISTRY.md) · [decisions](decisions/DECISION_LOG.md) · [opening limits](research/OPENING_STRATEGIES.md) · [resource readings](research/campaign/resources.json) · [rights](LICENSING.md) · [follow-up](NEXT_ACTIONS.md)

Keep the existing external data, archive, models, local-only witnesses, raw traces, publisher file and browser tools in place. The only approved learned asset in Git is [G12](../configs/release-model.json). Local reproductions of the release and fit matched exactly. No Malom data went into learning or deployment. The exact opening strategies remain private experiments. The first release at `674dbf9` exposed a grid sizing problem during screenshot review, now covered by the browser tests. Earlier research and measurements remain in the registry for comparison.
