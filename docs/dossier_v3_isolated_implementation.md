# Dossier V3 one-pass — offline isolated implementation runbook

**Version:** 2026-11-30. **Status:** implemented sandbox fixture only, inactive for production and normal Deep. This document does not authorize semantic research or launching a GitHub/scheduled worker.

Source proposal: PR #511, docs/dossier_v3_spec_proposal.md and docs/dossier_v3_research_prompt_proposal.md. Implementation: draft PR #512.

## What is actually implemented

- JSON schema for 18 unconstrained-content fields: config/dossier_v3_table.schema.json.
- Inactive versioned contract and isolation rules: config/dossier_v3_isolated_contract.json.
- Offline GitHub-owned model of a future ingest: scripts/dossier_v3_isolated.py; exact fixture assignment (appid, title, both year kinds), one incoming JSON, create-only accepted file and independent digest-bound receipt. A tampered candidate, accepted file, assignment, receipt, wrong AppID/title/edition/year, duplicated AppID or already occupied slot fails closed. Receipt is explicitly not canonical acceptance.
- A lossless Deep-facing preview with original full 18-field table, positive/negative/neutral observations by field and conflict text with local candidate indices. No fabricated Steam player IDs, source counts, dates or strict V2 bindings. Preview is not normal Deep work; current Deep has not been modified.
- A PR-only test workflow that does not read secrets, mutate GitHub, ingest real work, run games or publish anything.

## Isolated test invocation

Run from checkout:

    python3 scripts/test_dossier_v3_isolated.py -v

For manual experimentation create a disposable directory outside the repository:

    <fixture>/.dossier_v3_isolated_fixture
    <fixture>/assignment.json
    <fixture>/incoming/App_<appid>.json

The marker must consist of the exact single line:

    DOSSIER_V3_OFFLINE_ISOLATED_FIXTURE_ONLY

Example fixture assignment JSON:

    {
      "schema": "DOSSIER-V3-FIXTURE-ASSIGNMENT-V1",
      "items": [
        {
          "appid": "499180",
          "title": "Braid, Anniversary Edition",
          "original_work_year": 2008,
          "target_edition_year": 2024,
          "identity_verified": true
        }
      ]
    }

This is merely an illustrative fixture. Its identity_verified flag is not authenticated GitHub provenance or an owner authorization. The sample title/year data are used only to illustrate schema binding, not to trigger live research. Provide a syntactically valid 18-column JSON document in incoming/App_499180.json as specified in config/dossier_v3_table.schema.json. The script accepts arbitrary-length content in each free-text field.

Run:

    python3 scripts/dossier_v3_isolated.py validate --fixture-root /path/to/disposable-fixture --appid 499180
    python3 scripts/dossier_v3_isolated.py ingest --fixture-root /path/to/disposable-fixture --appid 499180
    python3 scripts/dossier_v3_isolated.py preview --fixture-root /path/to/disposable-fixture --appid 499180

The CLI writes only to the fixture root (accepted/ and receipts/) and stdout. It rejects a fixture overlapping the repository root or without the exact marker. The second ingest for the same AppID fails create-only; no retry is attempted.

## Architecture / safety preflight

1. **Owner now:** config/execution_ownership_contract.json keeps assignment, exact identity/scope/order, persistence, retry, completeness and Deep eligibility under GitHub. Worker does semantic research only; this module neither creates a semantic worker nor receives its ordinary chat output.
2. **Authorizing rule:** config/dossier_v3_isolated_contract.json permits only local disposable offline fixture tests. No current canonical contract permits V3 live writer, Deep reader, ownership cutover or scheduler.
3. **Control-plane boundary:** no GitHub responsibilities are assigned to chat; fixtures emulate what a future GitHub-only intake might do. Normal interactive chat is not a production runner.
4. **No new recurrence:** this source adds no live GitHub event hook, queue/retry/quota, scheduler, ongoing task or production handoff.

## Incomplete before operational V3

1. **Actual research-result transport:** there is no authorized integration that automatically captures a nontechnical semantic researcher's single table and hands it to trusted GitHub ingestion. Merely storing a response in chat does not cause a GitHub file to appear.
2. **Authentic GitHub identity/issuance:** fixture assignment is unauthenticated by design. A live implementation must pin immutable owner-authorized exact product/edition and work/snapshot binding; the researcher should not manufacture provenance hashes.
3. **Canonical reader/Deep binding:** existing Deep gates require exact accepted legacy/Lean evidence and negative/mixed references. The preview preserves relevant text but is not accepted. A separate versioned Deep contract/adapter, credible receipt, expiry and fidelity QA are prerequisites. Do not silently cast V3 data to strict V2.
4. **Semantic QA and performance:** future separately authorized same-six-game trial must compare Deep usefulness and full-clock Research→GitHub→Deep-readable time, not the current unit tests alone. Existing OLD vs Lean = 5 OLD_BETTER / 1 EQUIVALENT; complete cycle timing remains unknown.
5. **Activation:** no existing source writer, scheduling, production, progressive Deep scoring or pages changed in this PR. No production cutover or actual research run was performed.

**Note:** 18 fields and JSON schema guarantee a readable transport shape and exact identity at the fixture boundary, not high-quality research or independent proof of source truth. Quality remains a semantic regression question, not a counted-source acceptance metric.
