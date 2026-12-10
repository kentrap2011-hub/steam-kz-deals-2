# Deep Lite RESUME — minimal Library transport (owner correction 2026-12-09)

Explicit owner launch only, repository kentrap2011-hub/steam-kz-deals-2, main.
Require "Ручной запуск Deep Lite RESUME" and permission to save/archive under
/Deep-Lite-RESUME (no deletion). One exclusive analyst. No source, workflow,
schedule, direct state or unrelated production writes. GitHub owns assignment,
profile/Dossier validity, validation, ordinal scoring, acceptance and publication.
40 saved current results per submission (or smaller exhausted final scope).
Owner-approved 2026-12-10 exception: close a nonempty partial old-profile
cohort under its original proved manifest, never under a new profile.
No time/game quota. The owner explicitly accepts discovery of failed saves later.

## START — minimal metadata, not journal validation

Pin reviewed merged main once; read config/deep_lite_worker_prompt.md at the
same pin and the exact full profile and shared anchors as required there.
Use the pinned scripts/deep_lite_resume_bridge.js directly in Code Mode:

    const repo="kentrap2011-hub/steam-kz-deals-2";
    const source=(await tools.mcp__GitHub__fetch_file({
      repository_full_name:repo,path:"scripts/deep_lite_resume_bridge.js",ref:pin
    })).result.content;
    const {lightResume,directResume,buildResumePlan}=Function(source+
      "\nreturn {lightResume,directResume,buildResumePlan};")();
    const work=JSON.parse((await tools.mcp__GitHub__fetch_file({
      repository_full_name:repo,path:"data/production/pre_ai/deep_lite_work.json",ref:pin
    })).result.content);
    const plan=buildResumePlan(work,pin);

Do not emit or transfer the complete work/plan to the container. Code Mode
is stateless: reread the exact pinned source/work only when necessary.
Return the exact profile pin and read the complete shared reference_anchors once.
Read the whole pinned profile and complete Dossier of each game, not samples.
Do not rerun external research or add a semantic/ranking/QA stage.

List root/active metadata only as necessary to identify the one active folder.
Use lightResume.listFiles for complete paginated listings; no journal restore,
hash-chain replay, saved-result readability or ordinary-start historical plan checks.
Use active/<calibration_key>. If a folder from an older calibration exists,
list its names once to identify old sealed transport (legacy compatibility
below). For an unsealed old folder with checkpoints, run the narrowly authorized
old-profile closeout below BEFORE archival, including when current scope is empty.
An empty old folder or a proved same-profile anchor drift may be archived without
reading analysis contents. Do not silently archive an unresolved old-profile batch. Use a unique
archive name <old_calibration>--<UTC timestamp>: rename the folder using its
stable folder ID, then move that same ID into /Deep-Lite-RESUME/archive.
Perform the two ordered operations in one files__manage_library call; use
returned status, no separate readback. Never delete or overwrite. If a launch
was interrupted after rename but before move, finish archiving the renamed
folder rather than creating a second active folder. Create missing folders
only as authorized. If scope is empty, do not analyze. Ignore diagnostics.
If more than one active folder is listed, do not guess.

    const files=await lightResume.listFiles(tools.files__list,folder);
    const v=lightResume.progress(plan,files);
    text(v);

The filenames give the last saved sequence, the count and exact recorded keys.
Using the keys to skip completed current work is selection, not local validation;
do not infer a contiguous queue from a last AppID because GitHub may reorder it.
Do not read checkpoint contents at startup. Old V1/V2 names work without
migration writes. If the threshold is already reached, go straight to Submit.
The exceptional legacy-sealed journal (ready/intent/batch/sent files created
before this transport) is handled only by the retained directResume.reconcile
legacy path below; never append to a sealed old journal.

## Exceptional old-profile closeout (owner approval 2026-12-10)

Only for an unsealed older active calibration with saved checkpoints. Do not
analyze more games under the old profile or remap a checkpoint to a new key.
Use the previously listed names (no extra listing) and exact current GitHub work:

    const result=await lightResume.closeOldProfile(
      tools.files__list,tools.files__read,tools.mcp__GitHub__create_file,
      tools.mcp__GitHub__fetch_file,tools.mcp__GitHub__search_commits,
      {folder,currentWork:work,currentPin:pin,files});
    text(result);

The helper uses the original immutable main pin now recorded in each new
checkpoint filename. For pre-change unpinned light filenames only, it may do
one bounded lookup (up to 32 canonical writer commits before the oldest save).
It requires the original calibration, an actual profile-content change,
unchanged global non-profile bindings, and all saved keys in one original plan.
No new full-journal restore or per-game readback. Only assembly reads the
selected rows, once. Up to 40 saved rows, including a smaller nonempty cohort,
may be sent under that exact original manifest. GitHub independently determines
original authorization, same-sale continuity, Dossier and semantic compatibility,
duplicate handling and acceptance. A saved row is not an accepted result.

On submitted_not_accepted, archive the old folder using the existing procedure
and stop this launch. Next explicit launch uses the latest profile. On
same_profile_anchor_drift or empty_old_folder, use ordinary archival and exact
archive reuse. On legacy_sealed, follow legacy path. On original_manifest_unproved,
submission_unconfirmed, or other failure, keep the old active folder and report
the actual blocker; no retry or guessing a new manifest. Do not delete, overwrite
or discard unsubmitted files. No polling.

## One game at a time

Use pending_appids in pinned GitHub order. Fully read the exact Dossier, compare
against all shared anchors and relevant previous evaluations, author the same
eight-field canonical row. Preserve actual user ratings and comparative order.
No numerical score, self QA or economic evaluation.

For necessary comparative placement (NOT startup validation), call once per
launch as needed:

    const ranked=await lightResume.ranking(tools.files__read,plan,v.records);
    text(ranked);

New filenames contain interval, insertion metadata and immutable main pin. This uses no content
reads for new-format files. Old V1/V2 names lack placement metadata; the bridge
reads only their short headers when needed for comparison, never their full
analysis or historical plans for recovery. Retain the compact rank index and
update it in conversation after each save. Read only genuinely relevant
comparison rows via lightResume.readRows(tools.files__read,records).
If continuing the same launch and the index is already available, reuse it.
Do not list or reread the journal for each game. Choose before_key of the next
row in the same interval, or null for the bottom; no artificial reranking.

For archive reuse, list archive metadata once per launch (recursive pagination),
retain the exact-key lookup, and read only a matching row when needed.
lightResume.archiveMatches(files,keys) selects the newest stored exact key.
Reuse qualitative evidence and fit_status verbatim; compare current placement
using current anchors. For same-calibration exact reuse retain the earlier
interval and surviving relative order, using only the necessary archived
comparison metadata or rows. No full archived-journal replay or duplicate search.
Actual changed inputs have different keys; never rebind an old analysis to an
unrelated new input. GitHub still verifies input validity on intake.

Save immediately after each complete analysis:

    const artifact=lightResume.prepare(plan,{
      appid,seq,row,before_key
    });
    text(artifact);

Write artifact.payload to /mnt/data/ + artifact.name (one shell heredoc,
one final newline). Upload exactly once, create-only:

    await tools.files__manage_library({operations:[{
      operation:"upload",container_path:"/mnt/data/"+artifact.name,
      destination_path:folder+"/"+artifact.name
    }]});

Use the upload response as the result of the write. No wc/sha256sum, confirm,
readback, file listing, checksum, duplicate check, retry, or second write to
prove a successful save. If an upload explicitly fails, record the failure
briefly, do not claim that result saved, and continue; no verification or retry
loop. Increment sequence for the next new attempt; gaps are allowed.
For a successful upload retain the returned file ID and artifact.record for
comparison. Use the already known write count to decide when to assemble;
on interruption the next launch uses actual Library filenames. No extra
operation merely to confirm progress. Never reanalyze a result solely because
the transport has not been independently checked.

## Submit — one assembly and one GitHub create-only write

When the current batch reaches 40 saved results (or final smaller exhausted
scope; the old-profile exception uses the separate helper above), execute inside Code Mode:

    const result=await lightResume.submit(tools.files__list,tools.files__read,
      tools.mcp__GitHub__create_file,{folder,plan});
    text(result);

The helper obtains the file list to assemble the actual saved rows, reads the
selected result files as data, and preserves their established comparative order.
There is no separate integrity/duplicate/freshness/history/acceptance check,
no local batch checksum, packer or ready-file upload. Reading and parsing for
assembly is unavoidable, not QA. No content rewriting by the model.
If too few actual files exist, resume only the missing assigned games; if a
file cannot be parsed for assembly, report the actual blocker without deleting
history. GitHub owns canonical validation, stale/rejected items and publication.
No pre-check for an existing submission path; create-only prevents overwrite
of a present path. GitHub intake owns repeat results. No retry on failure or
ambiguous response; keep the saved rows. Report the real response.

On confirmed create success, archive the active folder under a unique
calibration--UTC timestamp name using the rename/move procedure above,
without further readback. This is archival
of submitted transport, NOT a claim of acceptance. Stop after submission.
A fresh explicit owner launch reads the next GitHub-prepared assignment.
No polling, GitHub state check, direct canonical writes or scheduler changes.
If archival fails, report it and retain the saved files.

## Legacy sealed compatibility only

For a journal already containing an old ready/intent/batch/sent marker,
use the existing pinned directResume.reconcile helper once, preserving its
original manifest and bytes. If it returns prepare_ready, use the existing
pinned scripts/deep_lite_resume_pack.cjs and recipe to materialize and upload
the old ready file; reconcile it. This is only an exception for previously
sealed transport, not a path for new lightweight checkpoints. On terminal
archive the old folder without full-journal restore; no new legacy seals.
Pending or blocked legacy submission remains preserved; report state.
No deletion or overwrite of old history.

Final compact report: actual assigned count, saved files restored by name,
newly analyzed/successfully uploaded, reused evidence, remaining to assembly,
actual submission commit/path if any, and real blockers. Distinguish upload
success from independently checked durability or GitHub acceptance.
