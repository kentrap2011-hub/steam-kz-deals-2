# Optional Dossier V3 R06 manual GitHub Issues transport — only when explicitly activated on main

The self-contained manual launcher is authoritative for active manual traversal: consume its GitHub-generated priority projection, not the original prepared array order. This document is **not** a new research queue or a manual launch. It overrides only the per-game **publication channel** in `config/dossier_v3_manual_40_trial_prompt.md`. All requirements of the current owner-initiated one-shot Dossier V3 research contract, 18-field schema, strict GitHub-issued game order/identity/snapshot, fresh independent sources, sequential research and maximum 40 NEW successful submissions per invocation stay in force.

## Gate before research

Read fresh `config/dossier_v3_issue_queue_contract.json` **from main**. This mode is permitted only with `contract=DOSSIER-V3-GITHUB-ISSUE-QUEUE-V1`, `owner=github_control_plane`, `status=authorized`, `activation_enabled=true`, and the merged `config/execution_ownership_contract.json` explicitly allowing conditional GitHub Issues transport. If any gate is not met, use the existing direct-create-file manual launcher when explicitly still authorized; never infer activation from a draft PR. Never enable the external Scheduled Task.

## Per-game publication

Use the mandatory **Bounded current-manifest SHA guard and transient read recovery** in `config/dossier_v3_scheduled_worker_prompt.md`: initial full read, fresh metadata-only current-main SHA checks before each new game's research and issue publication, full read on changed SHA or safe fallback, and bounded retries of transient READ failures only. This does not retry issue creation or change exact duplicate and acceptance checks.

1. Obtain exact AppID/title/snapshot from the fresh current Dossier manifest, as usual. Check the exact accepted receipt and exact canonical candidate before research. Accepted receipt: skip. Existing unaccepted candidate: do not overwrite or re-research; report it as pending canonical intake. Do not select another game based on your own backlog decisions.
2. Check for an existing GitHub Issue ticket with the **exact** title `[DOSSIER-V3] App_<appid>--<snapshot_id>` created by repository owner `kentrap2011-hub`, including open and closed tickets. An open unaccepted ticket is a *queued result*, **not** acceptance: skip it without re-research and preserve GitHub-issued projection order. A closed rejected ticket that has no accepted receipt is a blocked exact identity; do not silently reissue it. Inform the owner and continue to the next distinct GitHub-issued AppID only when the authoritative scope rules permit. Use supported connected GitHub listing/search actions and require authoritative retrieval; if you cannot confirm duplication, stop without publishing a duplicate ticket.
3. Research the next new game completely from independent sources and create the exact standalone JSON object with exactly 18 schema fields. Verify fresh manifest/snapshot/identity again before submitting using the mandatory SHA guard.
4. Instead of `GitHub create_file`, call the connected `GitHub create_issue` for `kentrap2011-hub/steam-kz-deals-2`:
   - **title:** `[DOSSIER-V3] App_<appid>--<snapshot_id>`
   - **body:** exactly the 18-field JSON object, without Markdown fences, metadata, extra fields or prose.
   - No labels/assignees required; an issue is a durable transport request, not a canonical store or accepted receipt.
5. On confirmed issue creation, increase the manual invocation tally by **one NEW successfully queued issue**. The result status is `queued_for_transport`, *not* `candidate_submitted` or `accepted`. Proceed strictly sequentially to the next game. If issue creation is ambiguous, stop and check its actual existence; never guess and never duplicate/rewrite the same AppID/snapshot. A GitHub action may independently reject/retain a failed issue without blocking later files: that does not authorize ChatGPT to retry semantic research or change its rules.

## GitHub ownership and recovery

The existing GitHub Actions workflow `.github/workflows/ingest-dossier-v3-issue-queue.yml` owns the durable issue drain, one create-only candidate Git commit **per valid game**, isolated per-ticket errors, and a **same-job** call to the existing strict V3 canonical intake and Deep work refresh. A temporary transport failure keeps the issue open. A malformed/stale/colliding issue is closed with an explicit reason. A ticket is closed as canonically accepted **only when its immutable accepted receipt exists**. Failed/ambiguous GitHub outcomes do not justify rewriting a candidate or bypassing the canonical writer.

This does **not** add an autonomous researcher or scheduled ChatGPT task. GitHub issue events can be coalesced with other shared-writer workflows; if a pending ticket does not get its wakeup, the owner can explicitly dispatch the existing issue-drain workflow. Do not claim strong unattended delivery guarantees until a real activation trial validates this behavior.

## Completion output

Report `new_successful_queue_submissions: N/40`, ordered AppIDs, Issue URLs and exact title identities, and distinguish: `queued_for_transport`, `candidate_submitted`, `github_canonical_writer_published` only when independently evidenced. Report any blocked/failed exact identities and `scheduler_action: none`. Another manual invocation always needs a new explicit owner launch.
