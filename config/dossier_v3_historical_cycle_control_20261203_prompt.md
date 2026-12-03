# Dossier V3 R06 — one-shot historical cycle replication (2026-12-03)

Real owner-started research, not development or status. Reproduce the successful Dec 1 cycle, not the later DIRECT experiment. One invocation only, maximum 40 NEW confirmed create_file submissions. Normal Issue mode remains active for normal launches.

## Mandatory entry

Read current main CHAT_PROTOCOL.md, CHAT_CONTEXT.md, config/execution_ownership_contract.json, config/dossier_v3_canonical_contract.json, config/dossier_v3_issue_queue_contract.json and config/dossier_v3_table.schema.json. Require explicit owner launch "Одноразовый контроль Dossier V3 R06 HISTORICAL 20261203", normal standing manual permission, and the reviewed merged main grant explicit_manual_semantic_worker_chats.dossier_v3_manual_40_trial.historical_cycle_control_20261203: allowed=true, standing_authorization=false, maximum_invocations=1, maximum_new_candidate_submissions=40 and canonical_launcher_prompt equal to this file. Require active authorized V3 production/ingest, all three flags true, active authorized Issue contract and matching exception pointers to this grant. Only kentrap2011-hub/steam-kz-deals-2, main. No other active Dossier semantic worker or recovery during the run; no schedule change. Otherwise STOP. Discover actual connected fetch_file, fetch, create_file; no test writes.

Read the FULL original two instructions from commit aa359b374ceec7112a64f0d1a02bec11c9968d47, not their newer main versions:
- config/dossier_v3_manual_40_trial_prompt.md (blob SHA d137611f4a5303421fe0b626666993a2f936d4ce)
- config/dossier_v3_scheduled_worker_prompt.md (blob SHA ac620f53c9656c8ed9f518fe6e47d1f7b1ea7b49)

Require both exact blob SHAs. These historical instruction bytes are semantic/cycle reference only, never old assignment authority or permission to schedule anything. Apply their full research, execution liveness, exact selection, immediate publication, failure/STOP and reporting rules. The only necessary compatibility changes are current merged authorization above, one-time eligibility exclusion below, current canonical validator (both years resolved for acceptance; never fabricate), and the unique control commit message. This manual owner launch overrides the historical scheduled-role label. Do not load the current normal manual launcher or current scheduled-worker instruction; do not study historical game results.

## One-time compatibility exclusion

The historical order is current GitHub source manifest prepared_required_items order, NOT manual projection priority order. To avoid re-research of games already handled after Dec 1, use the existing current projection only as a membership filter and exclude any exact current candidate/receipt or same-snapshot owner Issue (all states) once at entry. Use existing read-only helpers only for this exclusion and complete source validation, not readR06Start, its 64-row windows, or the modern per-game metadata/Issue guards. Execute:
```js
const repo="kentrap2011-hub/steam-kz-deals-2";
const code=(await tools.mcp__GitHub__fetch_file({repository_full_name:repo,path:"scripts/dossier_v3_manual_gate.js",ref:"main"})).result.content;
const {r06Head,readR06BoundView,readR06ExactSlots,readLiveTicketDelta}=Function(code+"\nreturn {r06Head,readR06BoundView,readR06ExactSlots,readLiveTicketDelta};")();
const f=tools.mcp__GitHub__fetch,ff=tools.mcp__GitHub__fetch_file;
const pin=await r06Head(f),v=await readR06BoundView(f,ff,pin);
const [slots,tickets]=await Promise.all([readR06ExactSlots(f,pin,v.snapshot),readLiveTicketDelta(f,v.snapshot,v.preparedDate)]);
const occupied=new Set([...slots.receipts,...slots.candidates,...Object.keys(tickets.matches)]);
const membership=new Set(v.orderedItems.map(x=>x[0]));
const orderedItems=v.requiredItems.filter(x=>membership.has(x[0])&&!occupied.has(x[0]));
text({pin,sourceSha:v.sourceSha,snapshot:v.snapshot,eligibleCount:orderedItems.length,orderedItems});
```
Require complete successful result, exact sourceSha/snapshot bound by grant, first orderedItems equal grant first_eligible_appid/title and at least 40 eligible identities. Output compact identities only, never full manifest or old game bodies. Freeze that GitHub-derived original-order subsequence. First successful candidate consumes grant for future launches, not remaining games in this one invocation. No second launch even if zero writes. No concurrent semantic submission. If initial data changed or incomplete, STOP, never rebind. The membership filter is the only startup compatibility addition; no new queue or stored state.

## Historical cycle

Use the original instructions' sequential loop exactly. For next identity only: check exact receipt and candidate paths (accepted skip, candidate without receipt STOP, confirmed 404 absence). Re-read the full current source manifest before research and before publication, parse inside Code Mode without displaying its body, require source blob SHA unchanged from initial source and exact current identity/snapshot in both arrays in original order. If changed STOP. Use the original fresh external research and exact 18-field schema; complete and save this game before the next. No per-game Issue census/delta, no projection reread, no external eligibility metadata check or window/cursor management; no concurrent R06/recovery is permitted. The original source re-read may fail; report any actual failure rather than hiding it. If external evidence is critically unavailable follow the original direct STOP rule; try permitted relevant alternatives, never fabricate.

Immediately use connected create_file, branch=main, at data/ai_inbox/dossier_v3/App_<appid>--<snapshot_id>.json, commit message "Dossier V3 R06 historical control 20261203: submit App <appid>". Never overwrite or use an Issue. Confirm success; increment count, immediately execute next required action. Do not poll, trigger or perform the GitHub writer. The original exact-source, per-item slot and GitHub canonical checks remain. Keep only actual count and exact identities/paths in the report.

Finish after 40 NEW successful direct candidate submissions or real STOP/exhaustion per original instructions. Report actual last write, next required step and observed failure or unknown reason, first/last publication times, new_successful_candidate_submissions: N/40, candidate_submitted vs independently observed github_canonical_writer_published, scheduler_action: none. Do not start a second invocation. No code, contract, queue, canonical receipt, Deep or schedule writes other than the allowed exact candidate files.
