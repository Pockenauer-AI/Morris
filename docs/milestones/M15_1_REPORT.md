# M15.1 · Public release and research showcase

31 December 2026 · [Public repository](https://github.com/Pockenauer-AI/Morris) · [Play](https://morris-ai.pages.dev/) · [Forschung](https://morris-ai.pages.dev/?lang=de#research) · [Research](https://morris-ai.pages.dev/?lang=en#research)

## Release record

| Revision | Result |
|---|---|
| [8224489](https://github.com/Pockenauer-AI/Morris/commit/822448974099acf6a7ce9699f9407de7f8aeeebd) | First public revision. Merged the showcase, reviewed all reachable revisions, pushed to private main and then changed visibility. |
| [a42f6b0](https://github.com/Pockenauer-AI/Morris/commit/a42f6b0ae83baab47c78bd3e6a71ffad83a98322) | Bilingual GitHub links and release checks. Deployed [this build](https://bfe6a2ed.morris-ai.pages.dev/) to the existing Cloudflare Pages project. |
| [Report history](https://github.com/Pockenauer-AI/Morris/commits/main/docs/milestones/M15_1_REPORT.md) | The first entry for this file identifies the handoff commit. Documentation and verification changes do not redeploy the site. |

The [README](../../README.md) connects a real turn-20 position to a reproducible loss. It separates static prediction, WDL-optimal turns, win rate, match score and proof coverage. Master can lose from the start. Only the nine 3–5 stone sectors with empty reserves and fresh history have the stated [match guarantee](../research/FIVE_ENDINGS.md). No training, new strength claims or extensions of proof scope.

The [asset directory](../assets/readme/README.md) contains one SVG banner, five SVG research diagrams, four actual screenshots and a share image. GitHub now lists the game homepage, a project description and ten topics. The public Open Graph image matched [social.png](../assets/readme/social.png) byte for byte at 1280 × 640 pixels.

## Publication review

- Confirmed the repository identity, owner access, default branch and remote references. Only main was on the server. All local milestone branches were merged. No tags, release assets, active workflows, artifacts, deployment keys, webhooks, pull requests, issues, discussions or wiki content required migration.
- Reviewed the original 35 commits and rescanned the publication revision including the new assets. Across 36 commits, 322 distinct paths and 456 distinct file objects, the only binary files were two fonts and the five new raster images. No file exceeded 370 kB. No history rewrite.
- The owner allowed existing author contact metadata to remain. New commits use the GitHub no-reply address. The approved publisher notice stays in the built site. No local publisher record or account credentials were committed.
- Reviewed secret-pattern matches, absolute paths and possible upstream source matches. Evidence tokens were configuration hashes. Shared include lines were ordinary headers. No credentials, bulk records, raw private runs, unauthorized parameters, copied restricted source or training data were identified. Ignored build and research directories stayed outside the Git tree and site allowlist.
- [Rights review](../LICENSING.md) covers the single approved G12 model, egwy7 MIT notice, both OFL fonts and GitHub’s MIT-licensed icon. No license was selected for the owner’s original work. Malom training and redistribution remain unresolved and excluded. No author contact.

## Checks and limitations

1. A clean checkout built the preview with the pinned esbuild package and no teacher. The first HTTP probe requested unversioned paths and received 404. Loading the names from the build manifest returned the exact files. Offline tests cover links, measurements, release identity, rules, 80 search references and 414 history checks.
2. Anonymous GitHub API and HTML requests confirmed public access. The README and its asset files matched Git. In signed-out Chrome all ten embedded images rendered, the heading links resolved and Play opened the live game. Mobile and desktop widths showed no README overflow. A broader Markdown check found 23 links to private research files. Those references are now local-only notes. The public documents use working links.
3. [Deployment](../DEPLOYMENT.md) used the existing static release process. The [receipt](../research/campaign/public-showcase.json) preserves the manifest and selected production measurements. A generic HTTP probe received 403. Chrome independently verified all eleven decoded response bodies against SHA-256 on production and both the new and [previous](https://2e46709d.morris-ai.pages.dev/) snapshots.
4. Production Chrome 159 and Firefox 162 each completed local, Master and 57-turn endgame tests. Each matched all 43 offline decisions and searches. The worker and rules match the five-stone player byte for byte. The 698-byte model is part of the 23,200-byte player. The full static output is 193,235 bytes including header instructions.
5. The [link checks](../../tests/github_links.mjs) covered English and German at widths of 320, 390, 721, 768, 881, 1,024 and 1,366 pixels in local Chrome and Firefox. On the public site, Chrome opened the navigation icon, footer link and five research links at 390 and 1,366 pixels in both languages. All **28** reached the expected GitHub URL with HTTP 200 in a separate tab with no opener. The research page remained open. Credits rendered Wörgl correctly.
6. The [60-turn replay test](../../tests/challenge.mjs) previously pinned the old revision at the changing site address. It now targets the old snapshot by default and checks the new revision with `--live`. Chrome reproduced both versions. Firefox reproduced the live version. All 30 replies from Master matched, including export and import checks.

Physical mobile hardware, Safari and an independent human review remain outside this verification. The original campaign’s review caveat still applies. Any research beyond M15.1 requires a new commission.
