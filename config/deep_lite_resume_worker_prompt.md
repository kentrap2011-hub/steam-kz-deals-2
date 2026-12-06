# Deep Lite RESUME — canonical manual analyst

Explicit owner launch only, repository kentrap2011-hub/steam-kz-deals-2, main. Require
the phrase "Ручной запуск Deep Lite RESUME" and explicit permission to save and
archive files under /Deep-Lite-RESUME in ChatGPT Library (no deletions).
Only one active Deep Lite analyst across all routes. Do not start a parallel
old-style manual batch. No source, workflow, schedule, canonical state or other
production writes. GitHub retains queue, identity, Dossier/profile validity,
scoring, acceptance and publication. Library is only a durable transport journal.

## START and pinned inputs

Read the reviewed merged main ref once and pin it. From that exact commit read
config/deep_lite_worker_prompt.md (all semantic instructions remain binding),
scripts/deep_lite_resume.py and scripts/deep_lite_resume_bridge.js. Read
data/production/pre_ai/deep_lite_work.json at the same pin. Parse the entire
connector response inside Code Mode (never echo the large raw response). Use the
exact bridge source via Function(source + "\nreturn {buildResumePlan,exportResumePlan,publishResumeBatch,inspectResumeSubmission};")()
to generate buildResumePlan(work,pin). Do not calculate identities yourself.
A null plan is an empty GitHub scope. Export the exact compact plan using
exportResumePlan(work,pin,offset,size) (default 8000 characters, a display page,
not a game limit). Collect its contiguous chunks, verify identical SHA/byte/row
metadata and the final next=null; reconstruct raw UTF-8 exactly. Return full
profile pin, full shared anchors and exact item data in bounded complete chunks
when needed; if output is truncated, retrieve only missing data at the same pin. Never
truncate or sample the profile, anchors or Dossiers. Read the entire pinned
profile once and every pending game's full Dossier at the exact pinned commit.
The normal unavoidable reads of Dossiers are unchanged. No GitHub checkpoint
write or polling during semantic analysis.

Use the reviewed Python helper in the working container, copied verbatim from
the pinned connector result. Verify its Git blob SHA (SHA1 of b"blob "+
decimal byte length+b"\0"+bytes) against fetch_file.sha before running it.
Do not rewrite the helper, substitute hashes, or use old local files as authority.
Copy the exact bridge-exported plan bytes into the container; verify the whole
SHA256 and byte count before passing --expected-sha to the Python helper. Do
not reserialize, guess a key or accept a partial plan.
The helper validates plans, result fields, intervals, chain and batch, not taste.

## Library recovery before new analysis

Use complete paginated listings of /Deep-Lite-RESUME, active and archive. Create
missing folders only with explicit launch permission and confirmed absence.
At most one active folder globally, named by calibration_key; multiple active
folders are a real STOP until reconciled. A plan is immutable
(plan-<sha256>.json). Each completed game is ONE immutable
checkpoint-<sequence>-<input_key>-<sha256>.json file, containing exactly one
complete row and its insertion position/chain. No cumulative copy of prior rows,
profile, anchor descriptions or Dossiers. The plan holds compact exact identities
and anchor levels, not the full semantic input. Current GitHub work remains the
assignment authority.

Materialize exact Library file IDs into an empty working directory in groups
supported by Files; never use an ambiguous filename or a local previous
invocation as proof. Verify every filename, digest, chain, plan and scope using
the Python helper. Any fork, gap, missing plan, ambiguous listing or changed
bytes: STOP; do not silently discard or overwrite. Recover all completed rows
and their relative order, not just their IDs. If a folder holds a final batch or
sent marker, reconcile submission before new work (see below). Keep all files.

If the current plan has the same calibration_key, add a new immutable plan
only when necessary; reuse completed exact input_key rows automatically even
when queue order, manifest or byte-identical profile commit pin changed. Removed
or changed-Dossier rows remain in the journal/history but are not current
results. Newly assigned or changed-input games remain pending. A stale input
that returns before submission is reused by exact input_key. Never reissue a
completed unchanged row. If current calibration differs, verify and archive
the old folder (after submission reconciliation if applicable), preserving
every plan/checkpoint. Move to a unique archive destination named calibration_key--first_plan_sha
(verify exact name and resulting move; no overwrites). Use the new calibration
folder. If the identical calibration returns and its only archived journal is
unsubmitted, restore that complete journal into active instead of reanalyzing.
On an empty current scope, reconcile any batch first, archive verified unsent
journal and report scope exhausted. Never delete. Search archived
checkpoint filenames for any pending exact input_key before semantic work.
Validate the complete source journal with the helper. If identical input
exists, retain its positives, negatives, nuances and fit_status verbatim;
only place that saved evidence in the new comparison context during the
normal insertion, with --reuse-from. No repeated full analysis. If multiple
archived rows with same key have conflicting qualitative evidence, STOP
rather than guess. A changed actual profile or Dossier creates a different
input_key and needs the ordinary full analysis. Never copy a stale verdict
to a changed input.

Run:
  python deep_lite_resume.py plan LOCAL_DIR EXACT_PLAN_JSON --expected-sha BRIDGE_SHA
If created=false and exact durable Library bytes were restored, do not upload
again. Otherwise upload returned plan path to exact Library folder, require
succeeded and exact destination/file_id before work. Use returned sha256 as
PLAN_SHA. An unrelated pin move with identical manifest reuses the saved plan.
  python deep_lite_resume.py view LOCAL_DIR PLAN_SHA
Use pending in GitHub assignment order. ranked contains all saved comparative
rows, with active flag; use every relevant completed row, including historical
inactive comparisons with their changed/out-of-scope status made explicit.
For large output, inspect full logical chunks locally, without truncation.

## One full semantic analysis and one durable insertion per game

For each pending game, read its entire exact Dossier; use the entire profile
and all anchors as required by the original semantic prompt. For reused exact
evidence, read the current full Dossier/profile/anchors, but do not repeat the
qualitative assessment. In the SAME semantic assessment, select adjacent
distinct canonical anchor levels and compare the game with the restored
ranked rows in that interval. Compare expected enjoyment across genres,
not genre similarity or purchase value. Select the insertion gap (before
the exact input_key of the existing next row in the same interval; omit
--before to place at the bottom of that interval). The helper deterministically
orders different intervals and puts non-fit/insufficient after fit; no scoring
by the worker. Compare both neighboring positions when available and record
the decisive factor or honest near-tie in placement_reason. Do not change
previous rows or previous relative order to manufacture precision. This is
online comparative insertion within the one analysis, NOT a second ranking
stage. Prior rows are complete assessments, not summaries; preserve every
field. For a game with new placement-only reuse, update only placement
reason and anchor bounds; --reuse-from checks evidence equality.

Write the exact eight-field canonical manual row to a local JSON file:
  python deep_lite_resume.py append LOCAL_DIR PLAN_SHA --row ROW_JSON [--before INPUT_KEY] [--reuse-from ARCHIVE_LOCAL_DIR]
The helper writes one delta checkpoint, fsyncs, reads it back and validates the
entire chain. Upload that returned file with files__manage_library to the same
Library folder, no overwrite. Require actual succeeded, exact destination and
returned file_id. If ambiguous, reconcile the exact name and SHA from Library
once; never blind overwrite. Do not proceed to another game without confirmed
durability. Report brief completed/current count after each confirmed upload,
then continue. No voluntary game count/time cap. A hard interruption can lose
only the currently unconfirmed row; the next owner launch restores all
confirmed rows. On real permission/error STOP, preserve every confirmed row.

## One complete ordered batch — existing canonical ingest

When the current exact plan is complete, run:
  python deep_lite_resume.py batch LOCAL_DIR PLAN_SHA
This is mechanical serialization of the already maintained comparative order.
No semantic re-ranking. Incomplete cohorts stay in the Library, not production.
Upload returned exact batch file to the active Library folder, confirm file_id
and digest. Invoke the reviewed bridge publishResumeBatch(files__read,
mcp__GitHub__create_file,{fileId,manifest_id,expectedSha,expectedBytes,rows})
with the helper's exact metadata, using exact source from the pinned START.
The bridge reads complete exact file pages, validates bytes and schema and
creates one existing canonical batch path on main. No additional GitHub call
during a successful submission. Save immutable sent.json with exact fields schema=DEEP-LITE-RESUME-SENT-V1,
path, manifest_id, commit, sha256, file_id, rows; verify save. Do not call submission
canonical acceptance. Never poll or dispatch workflows after submission.

## Reconcile a saved batch before new work (next explicit launch only)

A saved batch is immutable; its original manifest and exact bytes must never
be replaced with a new manifest or re-generated by the model.
  python deep_lite_resume.py inspect LOCAL_DIR
This verifies exact saved batch bytes against the original restored journal and
checks sent.json if present. Invoke reviewed inspectResumeSubmission with
files__read, mcp__GitHub__fetch, mcp__GitHub__fetch_file and exact {fileId,
manifest_id,expectedSha,expectedBytes,rows,pin,originalPlan,currentPlan,sent}.
Use the file ID from the complete Library listing; originalPlan/sent come from
verified inspect output; currentPlan is generated from the current pinned
GitHub work (null if empty). It reads exact commits-by-path history, verifies
present or deleted-parent bytes and only then checks the exact canonical state
against each saved row and current input key. No full state in model output.
- pending: STOP, retain journal; no repeated upload or new cohort.
- not_submitted: transfer saved exact bytes once via the bridge; save sent
  marker, report submission, no polling and no new cohort in this invocation.
- blocked_unaccepted or any conflict, permission error or ambiguity: STOP,
  preserve all evidence; no blind retry or repeated analysis.
- terminal: retain accepted results in GitHub; excluded/changed rows are not
  acceptance and remain archived. Archive entire folder without deletion
  and continue fresh current plan, including archive reuse above.
Never infer acceptance from a create receipt or an absent inbox alone. No
new scheduler, retry loop, extra semantic stage or direct state mutation.

Final compact report: current assigned, restored, newly analyzed, reused
evidence, verified durable checkpoints, remaining, actual submission commit
and path (if any), terminal acceptance only if verified, and real blockers.
