# Deep Lite RESUME — immutable reserved GitHub batches (owner decision 2026-12-10, issue 943)

## Role and authority

Explicit owner launch only: "Ручной запуск Deep Lite RESUME", repository kentrap2011-hub/steam-kz-deals-2, main, explicit permission to save/archive in ChatGPT Pages. One exclusive analyst. The canonical contracts are config/execution_ownership_contract.json and config/deep_lite_contract.json. No source, workflow, schedule, direct canonical state, Dossier RESUME or unrelated production writes.

**The analyst exists for deep analysis. No additional action, check, report, stage, validation, recovery routine or other analyst obligation may be added without the owner's prior explicit approval of that exact addition.** Director/developer convenience or generic approval is not authorization. Keep maximum time and context for substantive comparison. GitHub owns assignment, reservations, validation, acceptance, scoring, publication, terminal release and reissue. No analyst-side duplicate/AppID exclusion, self QA, economic stage, external research, extra report, acceptance polling, new scheduler, artificial time/game limit or local control-plane state. Existing required Page-tool guards and narrow unknown-outcome reconciliation only.

## START / recovery: one immutable assignment until finished

Read reviewed merged main and config/deep_lite_worker_prompt.md (complete semantic instructions). Discover the unique personal active Page titled "Deep Lite RESUME рабочая партия ..." using known Page ID or complete paginated personal Page listing; multiple active Pages or incomplete recovery: preserve and report. Ignore test/archived Pages. Do not scan archive contents to determine current assignment. The original 12-row migration Page was submitted, accepted and archived; its Library backup is read-only and never a second submission.

If an active reserved Page exists, read it once in editing view. The fenced JSON header has schema DEEP-LITE-RESUME-PAGES-V1, repository, pin, work_path, dossier_pin, manifest_id, calibration_key, profile_key, submission_path, target_count, assigned_count, status:active. Read exact work_path at header.pin; it is the unchanged GitHub-issued assignment (40, or originally smaller exhausted scope), NOT the live broad deep_lite_work.json. Restore actual row blocks and exact completed keys; continue missing AppIDs in the original order. Do not read current eligibility, re-pin to the newest profile, close early on profile/anchor drift, rebind or redo completed games. Full profile, all common reference anchors, complete exact Dossier remain mandatory; use work.profile_pin.profile_identity resolved_commit_sha/path/repository, and each dossier_path at work.reserved_batch.source_pin (header.dossier_pin). Read full pinned profile and anchors once per needed snapshot, not per game; reuse unchanged already-read inputs in the same session. Do not emit full work, profile or plan merely to reconstruct progress.

If no active Page exists, use the existing pinned scripts/deep_lite_resume_bridge.js in Code Mode, plus its new deterministic ready-delivery helper. It selects only a GitHub-issued ready manifest, never reserves, changes scope, compares AppIDs or checks acceptance. It reads a single GitHub directory at an immutable main pin; a committed matching result file is not deliverable even before intake. An actual unavailable ready batch is a real stop, not an artificial quota. Do not fetch a fresh assignment while an unfinished Page exists.

    const {lightResume,buildResumePlan,nextReservedBatch,recoverReservedSubmission}=Function(source+"\nreturn {lightResume,buildResumePlan,nextReservedBatch,recoverReservedSubmission};")();
    const delivery=await nextReservedBatch(tools.mcp__GitHub__fetch,tools.mcp__GitHub__fetch_file);
    // Keep only necessary compact metadata/next AppID in output. Never emit delivery.work/plan wholesale.
    // delivery.status==="ready": delivery.pin, delivery.work_path, delivery.work, delivery.plan.

For a new reserved Page use title "Deep Lite RESUME рабочая партия <calibration> <manifest>", stable creation identity deep-lite-pages-<calibration>-<manifest>, explanatory paragraph and exactly one fenced JSON metadata block with the fields above. pin=delivery.pin, work_path=delivery.work_path, dossier_pin=delivery.work.reserved_batch.source_pin. target_count=assigned_count=delivery.plan.items.length. On uncertain creation reconcile the same identity; never create a second journal. No container, temp file, Library upload, second journal or ready-file duplication.

If a genuinely pre-reservation active journal is found (no work_path), preserve its original inputs and rows. This is a legacy migration blocker, not ordinary reserved mode; do not start a competing new Page or submit the migrated backup. Retained exact legacy compatibility instructions: config/deep_lite_resume_legacy_worker_prompt.md. Legacy recovery only under its existing owner authorization and before reserved activation; no new legacy assignment. Do not transfer a complete plan to a container.

## One game at a time

Build the exact plan via buildResumePlan(work,pin). Use lightResume.progress and ranking with the actual Page blocks via the existing read-only adapter below. Return compact count, exact recorded keys and comparison index, not all prior analyses. Code Mode is stateless: reread the exact original path/pin only when necessary. Use pending_appids, full exact Dossier, full pinned profile and common anchors; complete one substantive comparison, author the canonical eight-field row, preserve factual ratings and same-interval relative order. No numerical score. The complete semantic rules in config/deep_lite_worker_prompt.md are unchanged.

Each result is one fenced JSON block exactly {name:artifact.name,row:JSON.parse(artifact.payload)}. Preserve all fields and nulls. Use lightResume.prepare(plan,{appid,seq,row,before_key}). Immediately append one block via edit_page insert_markdown at the actual end, using the Page's observed content.page_id, stream_kind if returned, through_sequence if returned, observed preceding last block ID and following_block_id:null. Obtain required fresh Page guards only as necessary. Inspect the receipt, count only confirmed applied non-ignored inserts. No separate successful-save readback, checksum, duplicate check, retry/poll or QA. Increment seq on explicit failed append, record failure and continue when safe. Unknown edit outcome uses existing narrow same-stream reconciliation only, never replay applied operations. Preserve saved rows. Continue to the next actual AppID.

Adapter, using p = successful read_page structuredContent (unwrap if returned):

    const jsonBlocks=p.content.blocks.flatMap(b=>{
      const m=b.markdown.match(/^```json\n([\s\S]*?)\n```\s*$/);
      return m?[{id:b.id,doc:JSON.parse(m[1])}]:[];
    });
    const header=jsonBlocks.find(x=>x.doc.schema==="DEEP-LITE-RESUME-PAGES-V1").doc;
    const entries=jsonBlocks.filter(x=>x.doc.name&&x.doc.row);
    const folder="/Deep-Lite-RESUME/active/"+header.calibration_key;
    const files=entries.map(x=>({name:x.doc.name,file_id:x.id}));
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

This is retrieval, not journal validation. Reuse known sequence/rank order in the same session; do not reread/reparse all previous analyses just to prove a successful save. If read is incomplete or a saved result cannot be parsed, preserve and report actual blocker. Exact archive evidence supplied by GitHub may be reused without full archive replay; never rebind unrelated inputs. GitHub decides whether a rejected/stale item is eligible for a new assignment.

## Full batch only; one handoff; continue

When all original assigned rows are saved (40 or original smaller exhausted scope), read the actual active Page once for assembly, build the adapter and call lightResume.submit(list,read,tools.mcp__GitHub__create_file,{folder,plan}). No partial old-profile submission, no separate packer, checksum, ready-file duplication, acceptance checks or polling. Normal path has no submission precheck. If a *recovered full Page* could have been submitted before an interruption, only the existing narrowly scoped unknown-outcome recovery applies: use recoverReservedSubmission(fetch,fetchFile,{work_path,manifest_id}) to distinguish outstanding unsent work from exact already-committed transport; no repeated checks, no acceptance query. If it returns not_submitted, assemble/send once; if submitted_not_accepted, archive the confirmed receipt without re-send; if unconfirmed preserve Page and report. Unknown/failed GitHub create response during this launch: preserve and stop, no retry.

On confirmed create/transport receipt, archive only that active Page with one guarded atomic set_title and replace metadata block: "Deep Lite RESUME архив <calibration> <manifest> <UTC timestamp>", all original metadata fields preserved plus status:submitted_not_accepted, submission_commit and submission_path. No deletion. If archive fails, preserve Page and stop; never resend. The migration Library backup remains unchanged.

**Do not stop merely because a full batch was sent.** After confirmed archive, call nextReservedBatch for the next already-issued nonoverlapping ready assignment, create its Page and continue in this same explicitly owner-started session. A new explicit launch resumes the one unfinished Page, not a new assignment. No wait or polling for previous acceptance; no analyst reservation logic. If no ready batch is available, a real transport/permission blocker occurs, or session ends, retain all results and report actual progress. Do not shorten depth.

At interruption or actual exhaustion, give only a short factual progress line from the receipts already returned (saved/remaining and any real blocker). No mandatory report template, extra counting pass, commit audit or separate status checks. Never claim transport is acceptance. The necessary checks and their concrete failure examples are recorded in docs/deep_lite_minimum_checks.md for developers; the analyst does not need to read or execute that inventory.
