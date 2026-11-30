# ЧАТ 1 — Dossier V3 GitHub intake + canonical Deep integration

**Date:** 2026-11-30. **Repo:** kentrap2011-hub/steam-kz-deals-2. **Direct owner instruction:** "Заканчивай" (complete technical intake before researching games). **Source chain:** draft PR #511 design → draft PR #512 V3 table/isolated fixture → draft PR #513 canonical transport/Deep implementation. **Status:** SOURCE_IMPLEMENTED_INACTIVE; final live activation, external publisher and real six-game research NOT DONE.

## Done in this PR

- Defined config/dossier_v3_canonical_contract.json with owner GitHub, source manifest, exact payload path, separate immutable canonical record/receipt, schema, Deep binding. All three stage flags false, status implemented_inactive and activation.production_enabled false.
- Added scripts/dossier_v3_canonical.py: candidate is a single exact JSON table in data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json. GitHub checks product identity and edition against the exact manifest + prepared-required set, manifest-before-candidate Git ancestry, original create-only candidate content and immutable Git source commit, no foreign/scope or changed records, original and edition years, and source TTL. Writer stores exactly once **per snapshot** under separate data/cache/dossier_v3 and data/control/dossier_v3/accepted, preserving old cache and prior refresh versions.
- Added .github/workflows/ingest-dossier-v3.yml, GitHub-owned current-main push intake with existing taste-steam-review-dossier-canonical-writer concurrency group. Action is inert until all flags + separately authorized active contract. On enabled candidate submission, it prepares accepted store and receipt in local commit, builds Deep work via existing scripts/build_progressive_pass2_work.py after local commit, then pushes both together. No new queue, scheduler, quota, Assembly or background researcher.
- Patched scripts/progressive_pass2.py with additive V3 per-version loader, exact acceptance and compatibility binding, frozen-work and preflight checks, protected _bound_dossier for Deep score/negative normalization, latest accepted V3 snapshot selection and Dossier stage projection. OLD and Lean paths unchanged as fallbacks when V3 is inactive; no V3 preview can be treated as Deep evidence.
- Added scripts/test_dossier_v3_canonical.py with 13 disposable Git source/negative/identity/freshness/refresh regressions; added .github/workflows/validate-dossier-v3-canonical.yml (PR-only, source flags fail if accidentally enabled). Runs existing 14 tests in scripts/test_dossier_v3_isolated.py too.
- Added docs/dossier_v3_canonical_integration.md with one-table candidate path, ownership/activation, append-only refresh and explicit external sender dependency.

## Actual technical validation

- At source commit eabbd28fd4e7e4ce49da6917dca68293abe1ea3f, focused PR-only Actions run 46391182084 completed **SUCCESS**, including 13 V3 canonical real-Git tests and 14 original isolated tests; exact final HEAD CI checked separately.
- Earlier failed runs 46390577813 and 46391009329 were **test fixture clock errors**: first generated-at fixed future relative to CI, then refreshed table checked at a time before its creation. Both test date assumptions were corrected without weakening real TTL/identity gates.
- Positive cases: owner manifest separated from immutable candidate by Git ancestry; exact AppID/title/snapshot; derived receipt committed and source/manifest crosschecked; Deep eligibility with different storefront vs original year; 2 negative + 2 conflict candidate refs bound and completed through actual normalize_negative_assessment; >1200-character negative detail retained; separate later snapshot accepted and earlier version retained; no overwrite.
- Negative cases: self-issued same-commit manifest+candidate, stale/wrong snapshot, uncommitted/tampered postpublication candidate, unassigned appid/title, missing original year, duplicate same snapshot, tampered store/receipt, expired/future dated evidence, symlink/path escape, disabled live flags, forged Deep binding.

## Boundaries still explicitly inactive

**No real V3 results yet.** No manual semantic research, Deep analysis of actual six, canonical main acceptance, actual Actions writer run, full end-to-end wallclock, or active scheduled sender. A ChatGPT response inside a chat cannot arrive inside GitHub unaided; an authenticated sender/coordinator must publish the one JSON file (the researcher itself should not do GitHub administration). That sender has not been installed or connected in this PR. Therefore it is wrong to declare the V3 production system running or fully autonomous.

**No false source claims:** research factual quality is not certified by the GitHub receipt. Exact issued AppID and title, time and bytes are validated, but original publication-year and gameplay opinions still require truthful research. No strict V2/Lean provenance is forged.

## Architecture / PRE-SEND

Authority: CHAT_PROTOCOL.md / CHAT_CONTEXT.md and config/execution_ownership_contract.json. Current OLD Dossier still authoritative. The new GitHub-owned intake never hands scope, order, state, retry or acceptance to the semantic researcher. It shares the existing serialized writer and Deep work builder, leaves production untouched. Contract status implemented_inactive + activation false + writer/reader/deep false are hard default-off; script requires explicit combined status authorized and activation.production_enabled true plus all flags before live acceptance. Architecture improvement routes are recorded in docs/dossier_v3_canonical_integration.md.

## Exact next transition (not yet authorized for live)

Review and merge PR #511, then #512, then #513 after exact final-head CI and independent QA. Establish and verify authenticated runtime publisher and a bounded real six-game V3 research-quality and full-cycle timing trial; only then separately approve feature activation and regular scheduling. Do not equate source-only success with production readiness. Do not add a second research/Assembly pass.

**Report conclusion:** GitHub source intake and canonical Deep adapter are coded and testable; external sender, real evidence trial and active production remain explicit open gates.
