# Deep Lite RESUME minimal transport — 2026-12-09

Owner explicitly requested elimination of redundant verification after each game, minimal filename-based resume and GitHub-owned acceptance.

## Source changes
- Base: main@90a7105252c6b0f7d80933f3ae127e9fc4f861b4; branch `fix/deep-lite-resume-minimal-transport-20261209`.
- `lightResume` is an alternative to the existing strict legacy transport, not a second semantic stage. Metadata-only startup, pure result serialization, one upload; explicit failed write is not counted, sequence gaps allowed, no retry/readback.
- New filename includes exact input key, ordinal span and insertion neighbor; old V1/V2 checkpoint files stay immutable. Legacy short headers are read only for needed ranking metadata. Archived exact keys reusable; no full journal replay. GitHub-issued scope and anchor levels remain authoritative.
- Assembly reads selected result contents once, keeps established order and invokes existing create-only manual batch path once. No local content/digest QA, ready upload, prior history check or acceptance poll. Old already sealed transport retains compatibility; no new legacy seals.
- Updated launcher, semantic prompt handoff, execution ownership, Deep Lite contract, procedural gate, route and decision rationale.
- Existing canonical intake, scoring, publication, workflow and scheduler unchanged. No live submission or Library mutation; 19 existing checkpoints remain available.

## Evidence
Code Mode executed the exact new bridge with synthetic mixed V2/light rows, gap recovery, reordered assignment, zero content reads during metadata start and preparation, correct rank order 2,1,3 and one synthetic create-only write: PASS. Added regression to existing direct RESUME Node test (including incomplete batch and archive lookup). Full repository CI and live 40-row connector submission have not been run here; Director must review exact HEAD before merge. No self merge.

## Status
SOURCE_IMPLEMENTED_PENDING_CI_AND_DIRECTOR_REVIEW. The main launcher remains unchanged until merge.

## Owner-authorized CI scope correction
- PASS2 core run 48324033608 exhausted the 8-minute job budget after legacy reanalysis (4m31s) and evidence explainability (1m29s). The PR changes manual RESUME transport, not PASS2 producers or scoring.
- Exact checked-out PR diff plus JSON-field/semantic-handoff proof routes transport-only changes to `deep_lite_resume_only`: retain standard PASS2 regressions and full site validation, omit only the five existing full_pass2-gated heavy checks. Unknown paths, shared ownership changes outside worker_may, semantic prompt changes, missing base proof or parse errors keep full CI. Dedicated Deep Lite workflow remains triggered by existing path filters. No workflow timeout, production logic, schedule or scoring change.
- Actual base/head shared contract and semantic prompt comparison confirmed transport-only. Added routing regressions; exact final HEAD native CI pending.
