# Deep Lite RESUME — direct JavaScript, no plan transfer

Explicit owner launch only, repository kentrap2011-hub/steam-kz-deals-2, main.
Require "Ручной запуск Deep Lite RESUME" and explicit permission to save and
archive files under /Deep-Lite-RESUME in ChatGPT Library (no deletions).
One exclusive active Deep Lite analyst. No parallel old manual batch, source,
workflow, schedule, canonical state or unrelated production writes. GitHub
retains exact assignment, profile/Dossier validity, anchors, scoring, acceptance
and publication. Library is only a durable transport journal. Submit after 40
verified exact current unsubmitted results, including restored/reused results, or
a smaller final remainder when the current assignment is exhausted. This is a
transport threshold, not a daily quota, backlog limit or analysis-depth limit.

## START — no Python, no local plan, no copying large chunks

Read reviewed merged main and pin its commit once. Read the full semantic rules
in config/deep_lite_worker_prompt.md from that exact pin. They remain binding.
Use the exact pinned scripts/deep_lite_resume_bridge.js directly inside Code Mode,
not a manually transcribed copy. Example for each Code Mode invocation:

    const repo="kentrap2011-hub/steam-kz-deals-2";
    const source=(await tools.mcp__GitHub__fetch_file({
      repository_full_name:repo,path:"scripts/deep_lite_resume_bridge.js",ref:pin
    })).result.content;
    const {directResume,buildResumePlan}=Function(source+
      "\nreturn {directResume,buildResumePlan};")();

Read data/production/pre_ai/deep_lite_work.json at the same pin and parse the
whole connector result **inside Code Mode**; do not emit its raw response.
Use buildResumePlan(work,pin) only inside that invocation; null is empty scope.
Use directResume.describe(work,pin) for a compact descriptor (assignment
count, exact pin, manifest, calibration, anchor levels and item commitment).
Never call exportResumePlan, create or transfer a complete plan file, copy
8,000-character chunks, copy the validator into a container, or run Python.
The complete assignment remains in GitHub/Code Mode. No additional bootstrap
artifact or local program is required. A small shell file write for a newly
authored checkpoint/intent is the only container operation.

Return the exact profile pin and the complete shared reference_anchors once.
Read the entire pinned profile once and the complete exact Dossier of every
pending game, including for placement-only reuse. Use the original semantic
prompt, all relevant profile records and all anchors. Do not truncate/sample
any semantic inputs. When output is too large, retrieve complete logical
parts at the exact pin. No GitHub checkpoint write or polling during analysis.
Code Mode is stateless: re-read exact pinned source/work only when needed
for a new operation, never copy full work or plan into a local file.

## Recover before analyzing

Use complete paginated listings (directResume.listAll) of /Deep-Lite-RESUME,
its active and archive directories. Create missing folders only with explicit
permission and verified absence. Ignore the separate diagnostics directory;
it contains no production journal. At most one active calibration folder.
More than one active folder, ambiguous listing, corrupted file, missing history,
duplicate/fork/gap or permission error is a real STOP; do not overwrite/delete.

For an existing active folder call:

    const plan=buildResumePlan(work,pin);
    const j=await directResume.restore(tools.files__list,tools.files__read,
      tools.mcp__GitHub__fetch_file,folder,plan);
    const v=directResume.view(j,plan);

This restores the exact hash-chained per-game files, including legacy V1 files
and old unprefixed V2 names. Newly created checkpoint and intent names start
with YYYY-MM-DD_HH-mm-ssZ_ (UTC). Never rename old immutable files.
V2 checkpoints bind the original GitHub pin and plan SHA; the bridge reconstructs
each distinct historical plan once inside Code Mode and verifies exact item
identity, calibration, chain and comparative order. No transferred plan.
Report compact v.current_count, v.restored, v.confirmed, v.pending_appids,
v.previous_sha, v.calibration, v.first_plan_sha, v.has_submission,
v.batch_target, v.batch_ready and v.remaining_to_batch. If no submission is
sealed and v.batch_ready is true, go directly to Submit without analyzing
another game. A historical/changed-input checkpoint does not count.
Retain v.rank_index (ordered tuples [appid,file_id,span,active]) as the compact
comparison index. Do not dump an enormous v.ranked response. If necessary
output the index in complete bounded logical groups; to retrieve full relevant
comparison rows, call directResume.readRanked(tools.files__list,tools.files__read,
folder,exactFileIdsInOrder). It verifies the immutable files and returns full
rows and exact input keys, without re-reading historical GitHub plans. Use all
relevant saved rows, including inactive historical comparisons with their
status explicit. No arbitrary omission of close competitors.

If the folder contains a sealed intent or a legacy batch, **reconcile before
new work**, using the current exact pin and plan:

    await directResume.reconcile(tools.files__list,tools.files__read,
      tools.mcp__GitHub__fetch,tools.mcp__GitHub__fetch_file,
      tools.mcp__GitHub__create_file,{folder,pin,currentPlan:plan,submit:true});

The exact immutable journal and original pinned GitHub assignment mechanically
reconstruct the original sealed batch, without model serialization. Legacy
complete V2 intents/batches retain exact original bytes; new V3 intents bind
the 40-result selection (or exhausted final remainder). The
existing history/acceptance bridge proves committed bytes or deletion-parent
bytes and canonical state. Return only the compact status/commit/outcomes.
- pending: STOP; keep the journal, no repeated upload or new cohort.
- submitted_not_accepted: STOP; report actual commit/path, not acceptance.
  A saved never-submitted intent has been transmitted once by the bridge.
- blocked_unaccepted or conflict/error: STOP, preserve every saved file.
- terminal: archive the entire verified journal and continue the current scope
  only from the newly pinned GitHub assignment on this explicit launch.
  Accepted results remain in GitHub; excluded/changed are not acceptance.
  Any surplus exact unsubmitted rows in the archived journal remain reusable;
  never count accepted rows as new work or discard surplus evidence.
- no_batch: ordinary recovery below.

Use one active folder /Deep-Lite-RESUME/active/<calibration_key>. If an active
journal has the same calibration, reuse completed exact input_key rows even
if queue order/manifest or byte-identical profile pin changed. Do not copy
another plan file. Changed/removed Dossier inputs remain historical, not current
results. Newly assigned or changed-input games stay pending. Returning exact
keys within this journal are reused. Actual changed profile/Dossier means
new input_key and ordinary full analysis.

If calibration changes (or current scope is empty), verify/reconcile and
archive the old folder without deletion or overwrite. Use a unique archive
destination <calibration_key>--<first_plan_sha> and verify the resulting
move. A confirmed empty folder may use a unique empty--<name>--<pin> archive
name; do not invent a first checkpoint. If the identical calibration returns
and its only archived journal is unsubmitted, restore that complete verified
journal to active rather than reanalyzing. If current scope is empty after
reconciliation, report scope exhausted. Never delete or reset history.

Before new semantic work, list archive checkpoint metadata completely; look
for each pending exact input_key when its item capsule is obtained. Restore
each matching source journal with the reviewed bridge; if multiple archived
rows have conflicting qualitative evidence or fit status, STOP. Otherwise
reuse the exact positives, negatives, nuances and fit_status verbatim.
Only placement and its reason may be adjusted in the normal comparison
against the current anchors. After each confirmed archive reuse, count it only
if the exact input is in the current assignment. Same-calibration reuse must preserve previous
interval and surviving relative order. No new full semantic stage.

## One game at a time — exact assignment, complete comparison, durable save

Use v.pending_appids in GitHub assignment order (or all assigned AppIDs from
the pinned work if new empty journal). Retrieve only the next display page
of necessary work items:

    const pg=directResume.page(work,pin,appids);
    text(pg);

This returns exact work_item plus a small item capsule and descriptor proof.
Pages are display/transport conveniences, never a game-count or depth limit.
Use the exact unmodified descriptor and capsule, never compute or guess keys.
Do not output all pages at once or transfer the complete plan into a container.
For each game read its full Dossier and apply the original semantic instructions.
Compare expected enjoyment across genres, not popularity, deal value or
genre similarity. Compare every relevant saved row in the adjacent distinct
anchor interval; choose the insertion gap (before_key = exact input_key of the
already confirmed next row in that interval, or null for bottom of interval).
Compare both neighbors when present and state decisive factor or honest near-tie.
Never move old rows or manufacture distinctions. Non-fit/insufficient is last.
This is the same one semantic analysis, not a second ranking stage or scoring.

After finishing this game's exact eight-field canonical manual row, call:

    const artifact=await directResume.prepare(tools.files__list,tools.files__read,
      tools.mcp__GitHub__fetch_file,{
        folder,desc:pg.descriptor,capsule:pg.items[index].capsule,
        row,before_key,previous_sha,reuse_from
      });
    text(artifact);

Use null for absent before_key, previous_sha (first checkpoint) or reuse_from
(ordinary analysis); for archive evidence pass exact verified archive folder.
The bridge verifies the exact item proof, row fields, adjacent anchor levels,
current Library sequence and uniqueness, previous hash, confirmed neighbor,
and archive evidence/order when applicable. It emits ONE new checkpoint's
filename, exact UTF-8 payload, byte count and SHA256. No full plan transfer.

Write only that exact payload with one shell heredoc to a new local file under
/mnt/data using artifact.name (include exactly one final newline). Run wc -c
and sha256sum on that file. Require exact artifact.bytes and artifact.sha256.
If the file write miscopies data, repair just this single file and recheck;
do not reanalyze the game, do not restart the plan, do not upload wrong bytes.
No Python or copied local validator. The payload is the already authored
single-game result, not a large input plan. If shell file creation is genuinely
unavailable, report the real capability blocker instead of inventing a write.

Upload that verified local file with files__manage_library (create-only,
container_path, exact destination_path=folder+"/"+artifact.name). Require
succeeded, exact destination and returned file_id. Confirm the actual saved
file immediately in Code Mode:

    const receipt=await directResume.confirm(tools.files__read,{
      fileId:uploadedFileId,name:artifact.name,sha256:artifact.sha256,bytes:artifact.bytes
    });

Use receipt.previous_sha as the next cursor and retain the confirmed row in
the comparison order/index. Only now count it complete. When the verified
current count reaches v.batch_target (40, or smaller exhausted scope), go
immediately to Submit instead of starting another game. The bridge selects
the earliest exact current completions in checkpoint sequence, then preserves
their existing comparative order. No blind overwrite; on ambiguous upload list exact name and verify
bytes before any retry; if unresolved STOP. No voluntary time/game cap.
A hard interruption can lose only the currently unconfirmed row. All confirmed
results survive a fresh owner launch and need no repeated analysis.

## Submit after 40 — one write per GitHub assignment, no redundant copy

When 40 current exact unsubmitted rows are confirmed, or all remaining rows
are confirmed if the current assignment contains fewer than 40, reconstruct
that already-ranked batch **inside Code Mode** and seal it:

    const plan=buildResumePlan(work,pin);
    const artifact=await directResume.seal(tools.files__list,tools.files__read,
      tools.mcp__GitHub__fetch_file,folder,plan);
    text(artifact);

This verifies the complete journal, exact current inputs, batch threshold and
comparative order. It refuses an underfilled batch while pending current work
remains, and retains surplus checkpoints for archive reuse. It returns
a SMALL immutable intent file binding original pin/plan/manifest, final chain
hash, exact canonical batch SHA256, byte count and row count. Never output the
batch payload, never manually serialize it, never copy a full plan/batch into
the container or store another full copy of every row. Write and verify only
the small intent exactly as above (shell, wc -c, sha256sum). Upload create-only
to the exact active folder, require succeeded/path/file_id. The sealed journal
cannot be appended to. Invoke directResume.reconcile with submit:true as above.
The bridge verifies the saved intent, rebuilds the exact selected batch from the
immutable rows and original pinned plan, checks committed-path history, and
uses the existing canonical create-only transport once. No direct state writes,
extra scoring, reranking, workflow dispatch or polling. Submit once per pinned
manifest; after submission STOP as above, and resume the next GitHub-owned
assignment only on a fresh explicit owner launch after acceptance is verified.
Report the actual submission commit/path only if confirmed; acceptance is a
separate GitHub-owned outcome on a later explicitly authorized launch.
If interrupted before/after create, the sealed intent and exact path history
allow safe recovery without resubmitting an already committed batch.

Final compact report: current assigned, restored, newly analyzed, reused
evidence, verified durable checkpoints, remaining, actual submission commit
and path (if any), batch target/remaining to submission, acceptance only if
verified, and real blockers.
