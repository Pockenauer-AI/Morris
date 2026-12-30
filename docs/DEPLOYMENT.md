# Deployment

Cloudflare Pages Free static hosting at [morris-ai.pages.dev](https://morris-ai.pages.dev/). HTTPS, project `morris-ai`, production branch `main` on [private GitHub](https://github.com/Pockenauer-AI/Morris). Never serve the repository root. The [Free limits](https://developers.cloudflare.com/pages/platform/limits/) include 500 builds/month, 20,000 files and a 25 MiB maximum per asset. [Git integration](https://developers.cloudflare.com/pages/get-started/git-integration/) supports private repositories. Wrangler 4.177.0 confirmed Pages access on 30 December 2026. Verify owner disclosures and the final output before publication. Keep credentials outside Git, logs and client assets.

## Verified G12 delivery

The [first G12 release](https://13c8bb5b.morris-ai.pages.dev/) corresponds to `abe6a65f46ffb11712e6307f4de06315cd8b825e`. [Production receipt](research/campaign/production.json), version directory `4bf4e82a974d9dc5f957`. The output contains 11 served assets plus 436 bytes of header instructions, 182,282 bytes total. The eight gameplay assets total 172,008 raw bytes including both fonts and 19,026 bytes for the rules and worker together. Same-origin reloads with response digest checks measured 114,746 B in Chrome and 114,704 B in Firefox, including 10,088 B for the player. All 11 bodies including separate notices totaled 119,092 / 119,050 B. Encoded bodies exclude HTTP headers, connection costs and subsequent cached traffic. We used Resource Timing because first-request worker byte accounting was inconsistent in the automation protocol.

Public Chrome 159 and Firefox 162 each completed a 52-turn local match and an 18-turn game against Master. No missing assets, console errors, outside requests or unexpected origins. Worker startup 237 / 529 ms including delivery on this connection. The warm non-solver decision median and p95 were 120 / 138 ms in Chrome and 136 / 163 ms in Firefox. After warm-up and network isolation, all 39 checks agreed with the unbundled player on moves, scores, depths, nodes, leaf counts, solved ranks and probes. A fresh worker still requires the scripts. There is no service worker or offline refresh guarantee.

The intermediate classical release `6ba506e8fc6531270707737584fc7dc3b33623b8` fixed a publisher encoding defect. Tests require Wörgl in both languages and a German browser default with an English URL override. One production check saw stale modules during deployment and failed. A second check after propagation passed. Content hashes in the filenames and a regression covering the app → worker → rules dependency chain address mixed versions. A tab open across a deployment may need a refresh. The earlier unversioned build directories are historical.

## First working release · 30 December 2026

[Public site](https://morris-ai.pages.dev/) · [first deployment](https://a5ecfb37.morris-ai.pages.dev) · source 674dbf98a2d1c7af2c4a133be501a0fcf9afb2ed. Static Pages Direct Upload. Initial creation delegated to Workers without assets and failed. Selecting the supported Pages target created only the named project. For all subsequent uploads use ordinary Wrangler Pages deploy. [Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) cannot be converted in place to Git integration. Neither DNS nor unrelated projects changed. No Functions, paid services or custom domain. No monetary charge incurred by this workflow. Account-wide subscription and invoice status were not changed or independently audited.

The standard Git integration could not be established through the available login. The GitHub CLI lacked access to enumerate app installations. The new private repo had no CI credentials. The [local pipeline](../scripts/release.py) automatically tests, pushes, confirms remote main, publishes and verifies when the maintainer runs one approved release command. Arbitrary remote pushes do not publish. No general access token was minted or transferred. Only the static allowlist is uploaded. Keep project-created workers, upstream readers, training output and account details out of the web root.

The owner confirmed reuse of the existing public publisher notice from Fox & Hen. Only the approved media owner, municipality and email fields are injected into the disclosure. Retain the verified publisher file at ignored `build/publisher.local.json` with those three fields (name, municipality, email) and boolean confirmed. Never copy the phone, home address, account identifiers, or a full configuration file into the site. No owner details are needed for a preview.

### Reproduce

Run from the root with Node 24, installed Chrome, GitHub CLI, Git and Python. Use approved logins for the correct accounts. The [build lock](../configs/hosting/) pins Wrangler 4.177.0 and esbuild 0.28.2, and the [QA lock](../configs/qa/) pins Playwright Core 1.66.1 and the font packages. On a new machine only, set up project-local packages as follows.

```powershell
New-Item -ItemType Directory -Force build/hosting,build/weblab
Copy-Item configs/hosting/package*.json build/hosting
Copy-Item configs/qa/package*.json build/weblab
npm.cmd ci --prefix build/hosting --ignore-scripts --no-audit --no-fund
npm.cmd ci --prefix build/weblab --ignore-scripts --no-audit --no-fund
```

The original laptop also has the owner-approved isolated Firefox 162.0.1 in ignored `build/browsers/firefox-1589/firefox/`. The Playwright archive was 134,674,376 B with SHA-256 `2afcddb9c7b9a62f3c90a89c8ec6825295ea2c3fe0f62ccb53a8bde180fe2771`. Its files total 375,720,158 B. In a fresh checkout the runner reports Firefox as skipped if unavailable. Reinstall only within the owner's download authorization. The current public verification used both browsers.

```powershell
$py = "$HOME\miniconda3\python.exe"
& $py -B scripts/release.py
# For new audited assets only, review the inventory and actual contents before approval.
& $py -B scripts/release.py --inventory
# After review, update configs/site.sha256 and commit the approved version.
# Only on clean main with release authority
& $py -B scripts/release.py --ship
# Verify the existing release again without publishing
& $py -B scripts/release.py --verify
```

Build only with `node scripts/site.mjs` for preview or add `--public` for an eligible release. Read the version from `build/site/preview.json` or `build/site/public.json` and use `build/site/builds/<version>/preview` or `build/site/builds/<version>/public`. Only the latter is eligible for upload. The [builder](../scripts/site.mjs) excludes unknown files, unsafe text, unexpected binary digests and private paths. The review manifest locks source inputs. Inspect the content before writing reviewed output of `--inventory` as ASCII to `configs/site.sha256`. SHA-256 protects exact bytes, not the provenance of newly added files. Retain the approved model record and license notices.

Browser tests cover complete games, keyboard moves, captures, undo, cancellation, replays, navigation, mobile widths, console errors, requests, source identity and exact asset hashes. A separate generic Python HTTP probe received 403 on the first deployment. The browser and Cloudflare CLI confirmed the site. Logs and receipts stay in ignored `build/hosting/logs`, `build/*-browser.json` and `build/deployed-<first twelve commit digits>.json`. A subsequent build replaces the manifest pointer. Keep release receipts with each deployment and use `--verify` while the appropriate manifest and tests are current. The first release's 12 served assets plus header instructions totaled 146,810 bytes. Rules, worker and search were 14,292 bytes.

For rollback select a verified production deployment in the Cloudflare dashboard and use its rollback action. Verify the served revision and bytes against the corresponding saved receipt and restore the equivalent tested sources on main with a new corrective commit. Alternatively restore only the intended web files and reviewed hashes from a clean known-good revision in a new branch, re-run tests, fast-forward main and ship. Never rewrite history. No rollback has been executed.
