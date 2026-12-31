# After the public release

The [verified website](DEPLOYMENT.md) is live at revision [484439c](https://github.com/Pockenauer-AI/Morris/commit/484439c2811709c4be126899dd4dcdce5998450b). The [M15.1 report](milestones/M15_1_REPORT.md) records the release of the source and research. A normal push alone leaves the public site unchanged.

## Check the handoff

For the existing Windows project, run from the root. The first three test files rely solely on project files and Python's standard library. The JS tests below use Node 24.12. The history test runs locally without either tablebase.

```powershell
git status -sb
git log -1 --oneline
git branch --no-merged main
$py = "$HOME\miniconda3\python.exe"
& $py -B tests/test_campaign.py
& $py -B tests/test_release.py
& $py -B tests/test_showcase.py
node tests/web_rules.mjs
node tests/search.mjs
node tests/history.mjs
```

- With the installed QA tooling, `& $py -B scripts/release.py` runs local preview tests. With the verified publisher record, `& $py -B scripts/reproduce_release.py` compares an isolated archive of the original release against all twelve hashes. Use [the deployment runbook](DEPLOYMENT.md) for credentials, public verification, rollback and separately authorized releases.
- [The 60-turn loss](../tests/fixtures/master-loss.json) opens in the game's New game dialog. With the approved browser tools and live version unchanged, `node tests/challenge.mjs --live` and `node tests/challenge.mjs --live --firefox` reproduce it while operating Black. No teacher installation is needed.
- For research, begin with [the registry](EXPERIMENT_REGISTRY.md), [materials](LICENSING.md) and [proof commands](research/FIVE_ENDINGS.md#reproduction). Recheck resource headroom. Keep the existing witnesses and external data. Avoid overwriting any frozen logs, ranks or model output.

## Highest-value work under a future commission

1. **Late placement.** Distinguish horizons from evaluation errors with a small, fresh development collection. Prioritize unique defenses and costly transitions such as the final placement before movement. Compare root verification against a larger net under the same wall time and complete byte limit. Use a new prospective test screened against all previous roots and their one-turn neighbors. Keep E14, E15, E18, E27 and E29 as observed evidence.
2. **Pressure.** The [E29 diagnostic](research/campaign/preference.json) gives mixed results. Estimate the benefit of the root preference against several new opponent families at equal time, in addition to equal node counts. Change the default only with a fresh, frozen decision rule and a convincing practical or safety gain.
3. **Product and review.** Seek independent human review when authorized, then test Safari and real low-memory touch devices, keyboard and screen reader behavior, and whether novice players actually enjoy the first two levels. Preserve the bilingual Unicode checks and illustrate the threefold and clock rules with observed play. A remote push trigger would require separate repository-scoped CI authorization. The current local command covers production.
4. **Exact play.** Estimate memory, storage, worst-case construction time and clock effects before adding a six-stone pair. A longer opening prefix must justify its bytes and its transition into approximate play. The [first finite policies](research/OPENING_STRATEGIES.md) reduced practical score. Full-game perfection would require proof across the uncovered states and every legal opposing reply.

There is no scheduled job or automatic publication queue. The original five-hour campaign does not authorize another campaign, additional transfers or use of restricted sources.
