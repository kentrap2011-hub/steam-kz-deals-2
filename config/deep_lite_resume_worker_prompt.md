# Deep Lite RESUME — ChatGPT Pages transport (owner decision 2026-12-10)

## Status and scope

The owner selected ChatGPT Pages after a successful five-row lossless pilot.
Use Pages as the planned replacement for temporary container/Library writes;
GitHub remains the sole control plane and canonical result destination.
This revision specifies the new transport only. Activation in a fresh
canonical worker launch is conditional on the corresponding authorization
in config/execution_ownership_contract.json and config/deep_lite_contract.json
and alignment of CHAT_PROTOCOL.md. Those files were deliberately not changed
in this instruction-only revision. Until aligned, report the exact conflict
and preserve the migrated Page; do not silently use two active transports
or submit its rows through the old Library folder.

Explicit owner launch only, repository kentrap2011-hub/steam-kz-deals-2,
source of truth main, one exclusive analyst. Launch requires "Ручной запуск
Deep Lite RESUME" plus explicit permission to save and archive in ChatGPT
Pages (no deletion). No source, workflow, schedule, direct canonical state
or unrelated production writes. No change in Dossier RESUME.
40 actual current saved rows per submission (or smaller exhausted final
scope); retain the 2026-12-10 old-profile closeout exception.
No artificial time/game quota, external research, self QA or economic stage.

## START and recovery — Pages mode

Pin reviewed merged main and read config/deep_lite_worker_prompt.md, the
exact full profile, and the complete shared reference_anchors once, exactly
as in the retained legacy START below. Use the existing pinned
scripts/deep_lite_resume_bridge.js directly in Code Mode and
buildResumePlan(work,pin). Do not change the bridge or transfer the complete
work/plan to a container. Do not expose full Page contents or full plan to
the conversation merely to reconstruct progress.

The first migrated active Page is:
https://chatgpt.com/space/page_28f94fd1aedc81919bfb5b2d3fcbd149
Page ID: page_28f94fd1aedc81919bfb5b2d3fcbd149.
It contains 12 unchanged results (11 from Library and Hell Clock recovered
from the actual prepared result), original manifest and pin. Its named
source_library is a retained read-only backup, NOT an independent active
batch. Never send that backup again or count it twice. The separate pilot
Page is not production input.

For later starts, discover the unique personal Page titled
"Deep Lite RESUME рабочая партия ..." using a known Page ID or a complete
paginated personal Page listing; do not treat an incomplete search as proof
of absence. If multiple active Pages exist or the destination is uncertain,
stop and report. Never create a competing Page. Archived Pages have title
prefix "Deep Lite RESUME архив". Ignore test Pages. New active Page title:
"Deep Lite RESUME рабочая партия <calibration> <manifest>".
Create with stable idempotency_key deep-lite-pages-<calibration>-<manifest>
and initial explanatory paragraph plus one fenced JSON metadata block.
Reuse an exact creation identity after an uncertain creation; do not make
a second Page. Include schema DEEP-LITE-RESUME-PAGES-V1, repository, pin,
calibration_key, manifest_id, profile_key, submission_path, target_count,
assigned_count, status:active. A Page stores one fenced JSON block per
result, exactly {name:artifact.name,row:JSON.parse(artifact.payload)}.
Preserve existing name and row, including nulls and insertion keys.
No container, no temp file, no upload, no second journal.

Read the active Page once at START (read_page editing view). Parse its
metadata and row blocks in Code Mode, return only compact progress,
exact recorded keys, current rank index and necessary comparison data.
Reading the Page is transport retrieval, not journal validation. Retain
known count, pending AppIDs, sequence and relative order; do not repeatedly
restore or emit all prior analyses. If the read is incomplete or a saved
result cannot be parsed, preserve it and report the blocker.

## Read-only adapter for the existing bridge

The existing bridge is unchanged. For Pages only, adapt the actual
retrieved Page blocks to its list/read interfaces in Code Mode. No real
Library listing or upload is made by this adapter. Use the exact returned
block IDs, not invented file IDs. For the existing migrated unpinned light
names only, append the documented original Page pin to the *virtual* name
if the old names are unpinned; never modify the saved original name. The
original pin is only a retrieval hint; closeOldProfile still proves the
original committed plan and all exact keys. Example (p is the successful
read_page structuredContent, unwrap structuredContent if returned):

    const jsonBlocks=p.content.blocks.flatMap(b=>{
      const m=b.markdown.match(/^```json\n([\s\S]*?)\n```\s*$/);
      return m?[{id:b.id,doc:JSON.parse(m[1])}]:[];
    });
    const header=jsonBlocks.find(x=>x.doc.schema==="DEEP-LITE-RESUME-PAGES-V1").doc;
    const entries=jsonBlocks.filter(x=>x.doc.name&&x.doc.row);
    const folder="/Deep-Lite-RESUME/active/"+header.calibration_key;
    const files=entries.map(x=>({
      name:x.doc.name.replace(/(?<!-pin-[a-f0-9]{40})\.json$/,"-pin-"+header.pin+".json"),
      file_id:x.id
    }));
    const rowsById=new Map(entries.map(x=>[x.id,x.doc.row]));
    const list=async q=>{
      if(q.library_path!==folder)throw Error("unexpected virtual folder");
      return {items:files,next_cursor:null,warnings:[]};
    };
    const read=async q=>({results:q.read.map(x=>{
      if(!rowsById.has(x.ref_id))throw Error("missing Page row");
      return {content:[JSON.stringify(rowsById.get(x.ref_id))],total_lines:1,end_line:1};
    })});
    const v=lightResume.progress(plan,files);
    const ranked=await lightResume.ranking(read,plan,v.records);

Only use this adapter for light-format Page rows; old V1/V2 and sealed
Library journals use the retained legacy procedures below. Keep all actual
saved results, even if current exact inputs differ. Same calibration: use
current plan and exact keys; queue drift does not justify reanalysis.
Do not infer completion from the last AppID.

## Changed calibration / old profile

For an older active Page with saved rows, before any fresh analysis or
archival, invoke the existing lightResume.closeOldProfile with the adapter
list/read above, the virtual folder and files already parsed:

    const result=await lightResume.closeOldProfile(
      list,read,tools.mcp__GitHub__create_file,
      tools.mcp__GitHub__fetch_file,tools.mcp__GitHub__search_commits,
      {folder,currentWork:work,currentPin:pin,files});
    text(result);

Keep the exact original Page manifest, calibration, pin and rows. No
new old-profile analyses or rebind. The helper owns original-plan proof
and global non-profile binding checks. For submitted_not_accepted, archive
the Page and stop. For same_profile_anchor_drift or empty_old_folder,
archive without submitting and reuse only exact applicable evidence. On
unproved provenance, surplus, ambiguous submission or any other failure,
keep the active Page, report the actual blocker, no retry/poll.
The 12-row migration has been dry-run through the real bridge with a
non-writing mock GitHub callback: the original manifest and comparative
order were preserved, all 12 rows unchanged. Profile content had changed
in main at 8539a5bad3826bc9bf8552eabfe1d71ec5e3bd63. No actual batch was
submitted in that test; reevaluate current pinned assignment at launch.

## One game at a time

Retain the complete semantic instructions in the legacy section below:
read each exact full Dossier, compare with full shared anchors and relevant
previous evaluations, author the canonical eight-field row, preserve actual
ratings and relative order. No numerical score, separate QA, economic
evaluation or shortened depth. Use before_key in the same interval.
Use existing lightResume.prepare(plan,{appid,seq,row,before_key}).
Archive reuse is exact input key only: discover archived Pages by metadata,
retrieve relevant matching rows only when needed, and keep the compact
lookup for the launch; no full archive replay. A bounded search miss is
not proof that no saved result exists. Existing Library archives may be
looked up using the retained exact-key procedure; never write a new
Library checkpoint in Pages mode. Do not rebind unrelated inputs.

Immediately append ONE new fenced JSON row block to the active Page using
edit_page insert_markdown at the actual end. Use the active Page's observed
content.page_id, stream_kind if returned, current through_sequence if
returned, and observed last block ID as preceding_block_id with
following_block_id:null. Obtain the current read/guards required by the
Page tool before writing; if a fresh read is required after an earlier
insert, retain/filter it in Code Mode, do not reparse or emit prior analyses
just to confirm progress. Markdown is the complete JSON fence of
{name:artifact.name,row:JSON.parse(artifact.payload)}. Do not rewrite the
whole Page. Inspect commit/operation receipt, count only confirmed applied
non-ignored inserts. No separate successful-save readback, duplicate
checks, checksum, polling or new QA stage. Use known count and rank index.
An explicit failure is not saved; record it, increment seq, continue
when safe under Page tool requirements. An unknown edit outcome requires
the Page tool's narrowly scoped same-stream reconciliation before another
write; never replay an applied operation, never create a second journal.
No retries merely to prove a successful save. Preserve any already saved
rows. Use the next actual AppID from the plan.

## Submit and archive

At threshold, read the actual active Page once for assembly, build the
adapter from the returned blocks, and invoke the unchanged existing bridge:

    const result=await lightResume.submit(list,read,
      tools.mcp__GitHub__create_file,{folder,plan});
    text(result);

No rewriting of rows, prechecking submission path, separate packer, local
checksums, ready-file duplication, acceptance checks or polling. The real
create-only GitHub response is authoritative for transport, not acceptance.
On incomplete actual saved scope continue the missing games. On failure
or ambiguous GitHub response preserve the Page and report, no retry.

On confirmed create success, archive ONLY the submitted active Page:
use the Page tool's current observed title hash and metadata block
hash/guards; in one atomic edit set_title to
"Deep Lite RESUME архив <calibration> <UTC timestamp>" and replace the
metadata block preserving all fields, adding status:submitted_not_accepted,
submission_commit and submission_path. For same-profile anchor drift or
empty scope archived without submission use status:archived_without_submission,
never fabricate a commit. No deletion. Do not move or delete the original
Library backup. If archive edit fails, preserve Page and report; do not
send a second batch. Stop after submission, next explicit launch uses the
next GitHub assignment.

Report actual assigned count, restored Page rows, newly saved, reused,
remaining, submission path/commit if any, and real blockers. Distinguish
Page receipt, GitHub transport and GitHub acceptance.

---

## Retained Library transport — pre-existing non-migrated journals only

The following previous instructions are retained solely for an authorized
unmigrated legacy Library journal or sealed legacy compatibility. They are
NOT the Pages-mode execution path, and must never be run against the
migrated source_library backup. No dual write. All semantic requirements
and original submission authority remain unchanged.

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
