# Deep Lite RESUME — durable ready batch (2026-12-08)

Owner correction: retain the complete ready package; do not reconstruct it for each retry. Confirmed live blocker: 43 immutable checkpoints, 41 exact-current results, target 40, old sealed intent; restore succeeded and reconcile exceeded Code Mode tool-call limit. GitHub submission/acceptance not confirmed.

Architecture preflight: config/execution_ownership_contract.json and config/deep_lite_contract.json retain GitHub ownership of assignment, exact identity, eligibility, scoring, acceptance, persistence and publication. Only the explicitly launched manual worker's transport changes. No new schedule, workflow, scoring, canonical-state mutation, semantic stage or quota. Existing 40-or-final-remainder selection and comparative order unchanged.

Implementation: prepareReady derives a compact ordered recipe from the verified journal. Small Node packer mechanically assembles exact immutable checkpoint bytes, verifies checkpoint SHA and final payload byte count/SHA, and saves one complete ready file before sending. Existing local files are reused; restored missing files are materialized raw. Ready filename binds exact source pin, journal tip and content SHA. Reconcile reads the ready file and performs existing history/acceptance checks and one create-only write, without rereading checkpoint contents/historical checkpoint plans. Existing V2/V3 sealed intents are migrated once by verifying chain and exact original sealed digest; legacy V1 batches remain readable. Preserve all old immutable files. No live Library, production data or schedule changes in this source-only PR.

Regression: extend scripts/test_deep_lite_resume_direct.cjs for exact legacy intent migration, ready corruption, changed order, no checkpoint rereads for submit/retry, 40 selection, surplus and smaller final remainder. Exact-head native CI and Director acceptance required. After merge, owner-launch recovery of the existing sealed journal is the real transport verification; no acceptance claim before GitHub confirms.

Status: source implementation; exact-head native CI and merge pending.
