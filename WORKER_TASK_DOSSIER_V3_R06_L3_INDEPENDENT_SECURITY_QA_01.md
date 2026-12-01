# WORKER_TASK_DOSSIER_V3_R06_L3_INDEPENDENT_SECURITY_QA_01.md

Repository: kentrap2011-hub/steam-kz-deals-2
Base branch / source of truth: main
Task ID: dossier-v3-r06-l3-independent-security-qa-01
Mode: INDEPENDENT L3 / SECURITY QA (read-only + bounded sandbox-only negative checks, report-only PR)
Worker slot: НОВЫЙ ЧАТ 2
Authorization: user explicitly requested one independent safety review on 2026-12-01. No new Research, source merge or production activation.

## Target
Independently verify the safety of the existing **source PR #513**, https://github.com/kentrap2011-hub/steam-kz-deals-2/pull/513. At assignment: source head `9600558774827cdbbd5bcb10cb56572a579bcb11`, base main. Source PR #513 combines #512 isolated parser and #513 canonical GitHub intake/Deep reader, default OFF, and reuses approved R06 process. Inspect actual current HEAD and actual material diff; if moved, review the new material delta. Do not review historical irrelevant files.

The user previously expressly authorized Director to merge this source PR without another decision, subject to all **mandatory** safety gates. This independent L3 QA is the one remaining non-CI gate. Source PR has 9/9 successful checks at its previously observed exact head, but verify live current status.

## START and independence
- Read `CHAT_PROTOCOL.md`, `CHAT_CONTEXT.md`, this entire task and only relevant `PROJECT_ROUTES.md`. Work in THIS repository alone; never use another repository. If a tool defaults to a different repository, stop and retarget explicitly.
- You are a separate NEW physical worker from implementer ЧАТ 1. Developer report `reviews/worker_reports/dossier-v3-r06-end-to-end-integration-01.md` is a navigation aid, **not** independent proof.
- Use source PR diff and canonical contracts to reason independently about risk. Existing exact-HEAD CI and real sandbox Action #46488374311 may establish bounded operational facts, but do not replace security analysis.

## Risk-specific QA
1. OFF / permissions: under all normal main/prod triggers the new writer/reader stay inactive until separately authorized; no unsafe GitHub Action permissions, workflow/branch injection, credentials leaking, test-mode bypass usable in normal prod. No unauthorized side effects on old Dossier, Lean, Deep, production, schedules.
2. Identity / admission: current GitHub-issued exact AppID,title,edition and original/target years; immutable manifest ancestry must precede candidate; reject self-issued same-commit manifest, forged/stale/future requests, TTL errors, incorrect paths/symlinks, altered bytes/digest/receipt, duplicate or mutable snapshot.
3. Writer and Git correctness: concurrency serialization with existing writer, safe append-only store and receipt, atomic Git change and recomputed Deep work, no partial accepted evidence or production overwrite under failure. Confirm actual GitHub actor and scope.
4. Deep eligibility: accepted version/identity/receipt/TTL binding required; negative and conflicting arguments addressable and preserved, no fictitious old V2 evidence/claims, OFF mode leaves existing canonical Deep unaffected.
5. Delivery/automation truthfulness: distinguish a successful one-record R06 sandbox Git push → Action → immutable Git acceptance → Deep preflight from uninstalled autonomous sender, active production or actual Deep semantic run. No claim that normal ChatGPT response magically becomes GitHub file.
6. Evidence: review narrow existing tests and CI; run only **targeted disposable, strictly sandbox** negative cases if needed to resolve a material security question. No reimplementation, extra game research, OLD/Lean comparisons, new schedules, new source PRs, activation or manual production. No broad repeat of already-green automated tests.

## Exactly one deliverable (no feature changes)
Create a separate **draft QA report-only PR** with only `reviews/worker_reports/dossier-v3-r06-l3-independent-security-qa-01.md`. Include exact PR #513 HEAD/base and diff scope, exact mandatory CI; independent findings and path/line or test evidence for each material L3 boundary; precise unproven areas; one definitive outcome **PASS_FOR_DIRECTOR_MERGE**, **FAIL** (concrete severity/impact) or **BLOCKED** (exact missing evidence); exact report commit and PR refs; one next Director action.

PASS is strictly for inactive **source merge**, never authorization to enable permanent production, schedule, sender or semantic Deep. If FAIL/BLOCKED, report exact problem and stop; do not fix code or auto-merge anything. If PASS, stop after report. Director then independently checks exact HEAD and merges PR #513 only if all required gates pass. User does not need another permission question for unchanged approved scope.

Do not modify Director registry/Board, CURRENT_TASK.md, canonical cache, source code, workflow or settings. Only repo `kentrap2011-hub/steam-kz-deals-2` may be read/written.
