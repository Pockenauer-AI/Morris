# Working in Morris

Do not use the Supabase plugin unless the owner explicitly requests it.

## Scope and stewardship

- Read the current owner prompt, [roadmap](docs/ROADMAP.md), [decision log](docs/decisions/DECISION_LOG.md) and latest report first. Work only on the commissioned milestone. Stop at its report. A roadmap entry does not authorize implementation.
- Preserve existing files and local changes. Keep Fox & Hen and other projects untouched. No unrequested cleanup, package removal, global configuration edits, paid services or cloud GPU jobs.
- Ask before large downloads or extraction, peer-to-peer participation (including uploads), external publication, contacting people, pushing or creating remotes. Never include credentials in a report or commit.
- Use Windows-compatible commands and isolated project dependencies. Prefer existing tools. For data use `MORRIS_DATA` or [paths.toml](configs/paths.toml) relative to repository root. Reject in-repository bulk storage. Recheck physical free RAM, free disk and peak scratch requirements before heavy jobs. Check Git status and ignored files before staging. Release models require explicit approval.
- Keep the engine independent of teachers, ML frameworks and UI. Respect [licensing boundaries](docs/LICENSING.md). Record provenance and permissions separately for code, databases, labels and models. Keep any GPL adapter isolated and out of client builds pending review.

## Research discipline

- Name the [rules profile](docs/GAME_RULES.md), perspective, units, action and terminal conventions. Distinguish board, turn position, pending capture and history state. Never treat missing data as a draw. Test independent geometry, all symmetries, transitions, tie sets and lookup parity before scaling.
- Separate direct measurements, source claims, derivations, proposals and unresolved questions. Link primary evidence with version or date. Include negative results. Never infer mathematical perfection from sample accuracy or match results. State proof scope, strategy coverage, progress and cycle treatment.
- Record revision, dependency lock, hardware, hashes, seeds, split ID, opponent versions, compute budgets and uncertainty. Keep held-out symmetry families out of training and tuning. Report WDL harm, practical strength, complete shipped bytes, RAM and timing together. Retain the smallest reproducible manifests. Stream large data.
- Update decisions when evidence changes a default. In each milestone report list changes, tests and failures, remaining risks, approvals and the next gate. Do not silently relax acceptance criteria.

## M1 engine invariants

- Read [the engine specification](docs/ENGINE_SPECIFICATION.md) and [v1 encodings](docs/POSITION_ENCODING.md). One complete turn includes any capture. Use checked input boundaries. Use fast paths only after validation and with generated actions. Never reinterpret raw struct bytes as records.
- Preserve the independent diagram-based Python oracle. Do not generate its rule tables from the native engine. Save and minimize a failing replay or position and add a permanent regression before rerunning. Use the [README commands](README.md#run-on-windows) including differential tests and the small-sector exhaustive run after changes to rules or geometry.
- Use literal position keys for repetition. Keep mover normalization and geometric transformations out of that identity. History-free results never settle an arbitrary clock or repetition state. Label synthetic zero-victim setups explicitly and exclude them from teacher parity claims.
- Preserve the distinction between provisional match rules and the M2 teacher qualification gate. Version any incompatible change to serialized conventions, profile semantics or teacher mappings.

## M2A teacher invariants

- Keep [egwy7](docs/TABLEBASE_API.md) external and pinned. Only the commissioned M2A acquisition was authorized. Confirm the current owner's scope before any new large transfer. Never turn retrieval into P2P, public hosting or Malom acquisition on that basis.
- No missing, invalid or corrupt value is a draw. Test the complete legal set and restore parent perspective once. Store graph outcome, decisive distance and any future strategic draw class separately. A failing child prevents complete optimal sets. Preserve the distinction between physical slots, canonical families and witnessed positions.
- Verify transport hashes before running the separate upstream reader on local files. Reproduce the [3-vs-3 result](docs/research/THREE_VS_THREE_VERIFICATION.md) with the teacher-free target before comparing. Keep resource-intensive artifacts in ignored scratch or the external data root. No test receipt grants redistribution rights.

## M2B teacher invariants

- M2B (local only, `docs/milestones/M2B_REPORT.md`) authorized a single Standard acquisition. The client stopped. Retain the archive. Do not start another transfer, seed, contact authors or publish on the basis of that commission.
- Check the installed inventory (local only, `docs/research/m2b/installation.json`), adjusted key, [API](docs/TABLEBASE_API.md) and [comparison mathematics](docs/research/MALOM_VALUE_SEMANTICS.md). Never substitute the original key or collapse negative draws into losses. A count is not a DTM. Exclude unsupported material and reject failed backups. Use all native ties.
- Keep generated upstream builds in ignored scratch. No GPL test code or teacher dependencies in the ordinary engine or standalone player. Consult the [rights matrix](docs/LICENSING.md) before systematic labeling, training, or distributing anything. Follow the handoff (local only, `docs/milestones/AUTONOMOUS_RESEARCH_HANDOFF.md`) only under a new commission.

## M3–M15 campaign invariants

- Start from [current status](docs/PROJECT_STATUS.md), the [campaign report](docs/milestones/M3_M15_REPORT.md) and [deployment procedure](docs/DEPLOYMENT.md). Keep the public deployment revision distinct from the public GitHub tip after [M15.1](docs/milestones/M15_1_REPORT.md). Preserve local-only witnesses, publisher details, credentials and evidence outside version control.
- Preserve the frozen F1 splits and selection records. E14, E15, E18, E27 and E29 are now observed. Use new prospective tests to select future players. Distinguish graph outcome, distance progress, history-aware results and practical match score.
- Keep Malom restricted to authorized private functional and aggregate comparison. No strategic labels or indirect training. Only the [approved G12 model](configs/release-model.json) belongs in a release. The finite opening records remain separate local research.
- Changing geometry, ending rank logic, action encoding or a minifier requires requalification of the affected proof and shipped behavior. Keep the 3–5 stone fresh-history claim separate from arbitrary histories. Use the [endgame checks](docs/research/FIVE_ENDINGS.md) and [browser release gates](docs/DEPLOYMENT.md). Never publish from an experimental branch or upload the repository root.
