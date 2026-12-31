# Deployment

Cloudflare Pages Free static hosting at [morris-ai.pages.dev](https://morris-ai.pages.dev/). HTTPS, project `morris-ai`, production branch `main` on [public GitHub](https://github.com/Pockenauer-AI/Morris). Never serve the repository root. The [Free limits](https://developers.cloudflare.com/pages/platform/limits/) include 500 builds/month, 20,000 files and a 25 MiB maximum per asset. [Git integration](https://developers.cloudflare.com/pages/get-started/git-integration/) supports private repositories. Wrangler 4.177.0 confirmed Pages access on 30 December 2026. Verify owner disclosures and the final output before publication. Keep credentials outside Git, logs and client assets.

## Current verified release · 31 December 2026

[Watch AI](https://morris-ai.pages.dev/) · [Pages snapshot](https://22ad0295.morris-ai.pages.dev/) · [Production revision 484439c](https://github.com/Pockenauer-AI/Morris/commit/484439c2811709c4be126899dd4dcdce5998450b) · asset version `5c44cb08c10ec261a524`

The requested spectator update adds five move intervals, a last-move display and manual steps while paused. The default is 2.5 seconds. The selection applies to the current page and survives restarts. A slow search or a busy device can extend the interval. Only the interface changed. Rules and worker hashes matched the previous release, with 23,200 player bytes and 195,969 bytes of static output including header instructions.

The first browser check could not locate the German selector by its exact label. Explicit label associations fixed it. The [browser checks](../tests/browser.mjs) passed in Chrome and Firefox locally and on the public site, including pause, step, speed changes, and the position editor. Both browsers completed the 57-turn ending on production. Chrome also reproduced all 30 Master replies in the 60-turn solo replay. One Chrome run on production with a 390 px touch viewport measured 756, 1,507, 2,508, 4,005 and 6,004 ms at settings of 750, 1,500, 2,500, 4,000 and 6,000 ms respectively. The same run checked single stepping, undo, language switching and restart. Physical phone timing remains untested.

## Previous GitHub showcase release · 31 December 2026

[Public game](https://morris-ai.pages.dev/) · [Pages snapshot](https://bfe6a2ed.morris-ai.pages.dev/) · [Release record](milestones/M15_1_REPORT.md) · [Output hashes and checks](research/campaign/public-showcase.json)

M15.1 deployed [a42f6b0ae83baab47c78bd3e6a71ffad83a98322](https://github.com/Pockenauer-AI/Morris/commit/a42f6b0ae83baab47c78bd3e6a71ffad83a98322) from public main. Static output version `334f8422de342cdd5676` adds GitHub navigation, a footer link and direct links to the source, methods, experiments, results and proof. The release guard now checks the public repository’s numeric ID, full name, visibility and default branch. The same Pages project, Direct Upload pipeline and asset allowlist apply. No credentials or automatic deployments on GitHub.

The twelve output files total 193,235 bytes. The eleven served files total 192,799 bytes after decoding. The 436-byte `_headers` file configures Pages. Fetching all eleven bodies transferred 123,494 bytes in Chrome 159 and 123,513 in Firefox 162. These totals include the license files. Both browsers transferred 11,963 player bytes. The worker and shared rules matched the previous release by SHA-256. Their combined 23,200 bytes compress locally to 10,333 bytes with Brotli.

Both browsers completed three production games, including the 57-turn ending, and matched 43 offline searches each. After the preview build, `node tests/github_links.mjs` checks seven widths and two languages locally. Add `--firefox` for the isolated Firefox build. With the production manifest in place, `node tests/github_links.mjs --live` checks the public revision and opens seven GitHub links in fresh tabs at 390 and 1,366 pixels in both languages. These checks require the QA tools below.

## Previous five-stone release · 30 December 2026

[Public game](https://morris-ai.pages.dev/) · [deployment-specific address](https://2e46709d.morris-ai.pages.dev/) · [production receipt](research/campaign/public-five.json) · [independent rebuild](research/campaign/reproduction.json)

Production revision `e8dcaf5253442718b813e82a05c0871a2898c049` on `main`, version `4d6f2750a6b94dcedf7e`. Output `build/site/builds/4d6f2750a6b94dcedf7e/public`. The campaign receipts below describe this earlier snapshot.

| Measurement | Chrome 159 | Firefox 162 |
|---|---:|---:|
| Initial page ready including network idle | 1,294 ms | 1,102 ms |
| Cold worker including delivery and one rejected request | 256 ms | 92 ms |
| First measured search after worker startup | 83 ms | 153 ms |
| Warm search median / p95 | 65 / 69 ms | 145 / 200 ms |
| Slowest measured solved response including construction | 155 ms | 402 ms |
| First game response with UI delay | 466 ms | 744 ms |
| Exact parity / offline decisions | 43 / 43 | 43 / 43 |

The two emitted player files total 23,200 B raw and 11,963 B in measured HTTPS response bodies. The eight gameplay assets total 179,162 B raw and 117,460 B delivered. All eleven served assets with the three notices total 189,000 B raw and 121,806 B delivered. The additional 436 B header configuration takes the build to 189,436 B. Local per-file gzip and Brotli estimates for the entire build were 121,291 and 114,657 B. They are separate from the actual measurements. Values exclude HTTP headers and connection overhead. Browser Resource Timing used a controlled same-origin reload of each asset, with byte length and digest verified. These are measurements on one laptop and connection.

Both browsers played the 52-turn local match, watched all 57 turns of the solved study, and completed an 18-turn game against Master. No missing assets, outside requests, console errors or time-limited divergences. Both checked English and German including Wörgl. The 320–1440 CSS pixel checks used emulated viewports. No physical phone or Safari measurement. A [further live test](../tests/challenge.mjs) independently drove Black against Master, disconnected after White's first turn, confirmed all 30 White choices, and exported and reloaded the [60-turn counterexample](../tests/fixtures/master-loss.json) in each browser.

The initial verification after upload still saw the intact previous release at the main hostname. The check rejected its revision. A second `--verify` succeeded without uploading again. The [readiness probe](../tests/readiness.mjs) now waits only when it receives a well-formed earlier revision, then requires the exact HTML digest before starting browser QA. Local stale-response, malformed-response and mixed-body checks passed. The new probe also matched the live page. A different hostname, bad status or changed same-revision bytes fail immediately.

To check the historical release on the Windows research machine, run `python -B scripts/reproduce_release.py` after installing the pinned tooling and providing the confirmed publisher record. It exports only the 30 reviewed inputs and package lock from the pinned commit, checks the installed esbuild versions, and builds in fresh ignored scratch. No tablebase, research paths, GPU, hidden weights, general account configuration or hosted credentials are required. The digest of **every file**, including header instructions, matched the deployed manifest. The test reuses the installed build tool and confirmed notice. No independent installation was required.

## Earlier G12 delivery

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

## Maintainer checks after launch

The local [release driver](../scripts/release.py) now verifies its own list of twelve allowed outputs. It checks the approved model identity, exact names, paths, digests, lengths, content fingerprints, version and byte totals, then requires the same manifest after browser tests and again before upload. [Six offline regression groups](../tests/test_release.py) use disposable files. Cases include a label file added to both the directory and manifest, a worker changed with an updated digest, a change after review, wrong totals and unexpected directories. Run `python -B tests/test_release.py` without network credentials. Keep the approved inventory in sync only after review. These additional checks ran locally against the existing release and require no change to the live site.

The [emitted endgame validation](research/FIVE_ENDINGS.md#checking-the-actual-release) pins the two public module digests and checks all representatives in a separate Node process. Those numbers belong to this version. Any future player will need to establish the corresponding evidence for its own bytes.

### Second public verification

The [23:17 UTC recheck](research/campaign/recheck-public.json) ran the updated verifier without uploading. It matched the same project, production deployment, revision, full manifest and every decoded file digest. Both browsers passed all three games, language and Wörgl checks, and 43/43 offline comparisons without additional requests. Observed warm median / p95 was 149 / 187 ms in Chrome and 178 / 194 ms in Firefox. Cold worker times were 81 / 127 ms and ready times were 885 / 1,245 ms respectively. The slowest solved response in this pass was 525 ms. CPU load, scheduling, cache and transfer conditions vary.

The two player files still transferred as 11,963 B in both browsers. Chrome matched the earlier all-assets total of 121,806 B. Firefox measured 121,871 B, with Brotli response lengths changing by +69 B for the app and −4 B for the stylesheet at unchanged decoded hashes. Gameplay bodies were 117,460 / 117,525 B.
