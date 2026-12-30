# Deployment

Target Cloudflare Pages Free, HTTPS, static output only. Never serve the repository root. The [Free limits](https://developers.cloudflare.com/pages/platform/limits/) include 500 builds/month, 20,000 files and a 25 MiB maximum per asset. [Git integration](https://developers.cloudflare.com/pages/get-started/git-integration/) supports private repositories. Wrangler 4.177.0 confirmed Pages access on 30 December 2026. No hosting change at initialization. Verify owner disclosures and the final output before publication. No credentials in Git, logs or client assets.

## First working release · 30 December 2026

[Public site](https://morris-ai.pages.dev/) · [first deployment](https://a5ecfb37.morris-ai.pages.dev) · source 674dbf98a2d1c7af2c4a133be501a0fcf9afb2ed. Static Pages Direct Upload. Initial creation delegated to Workers without assets and failed. Selecting the supported Pages target created only the named project. For all subsequent uploads use ordinary Wrangler Pages deploy. [Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) cannot be converted in place to Git integration. Neither DNS nor unrelated projects changed. No Functions, paid services or custom domain. No monetary charge incurred by this workflow. Account-wide subscription and invoice status were not changed or independently audited.

The standard Git integration could not be established through the available login. The GitHub CLI lacked access to enumerate app installations. The new private repo had no CI credentials. The [local pipeline](../scripts/release.py) automatically tests, pushes, confirms remote main, publishes and verifies when the maintainer runs one approved release command. Arbitrary remote pushes do not publish. No general access token was minted or transferred. Only the static allowlist is uploaded. Keep project-created workers, upstream readers, training output and account details out of the web root.

The owner confirmed reuse of the existing public publisher notice from Fox & Hen. Only the approved media owner, municipality and email fields are injected into the disclosure. Retain the verified publisher file at ignored `build/publisher.local.json` with those three fields (name, municipality, email) and boolean confirmed. Never copy the phone, home address, account identifiers, or a full configuration file into the site. No owner details are needed for a preview.

### Reproduce

From the repository root with Node 24, Chrome, GitHub CLI, git and the local Python installation. For a new environment create ignored `build/weblab` and copy the two [QA manifests](../configs/qa/) into it. Then run `npm.cmd ci --prefix build/weblab --ignore-scripts --no-audit --no-fund`. For a release, install the pinned CLI in `build/hosting` via `npm.cmd install --prefix build/hosting --no-fund --no-audit --ignore-scripts --save-exact wrangler@4.177.0` and use approved logins for the correct accounts. No installation needed on the original laptop.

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

Preview output is `build/preview`. Release output is `build/public`. The [builder](../scripts/site.mjs) rejects unknown files, unsafe text, unexpected binary digests and private paths. The review manifest locks every input with its hash. Browser tests check headers locally, complete games, keyboard moves, captures, undo, cancellation, replays, navigation, mobile widths, console errors, requests, source identity and exact asset hashes. A separate generic Python HTTP probe received 403. The browser and Cloudflare CLI confirmed the first site. Replaced that probe and verified the corrected pipeline. Logs and receipts are in ignored build scratch. The first release's 12 served assets plus header instructions totaled 146,810 bytes. Rules, worker and search were 14,292 bytes.

For rollback select a verified production deployment in the Cloudflare dashboard and use its rollback action. Verify the served revision and bytes against the corresponding saved receipt and restore the equivalent tested sources on main with a new corrective commit. Alternatively restore only the intended web files and reviewed hashes from a clean known-good revision in a new branch, re-run tests, fast-forward main and ship. Never rewrite history. No rollback has been executed.
