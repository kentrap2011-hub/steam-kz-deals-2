# King's Bounty catalogue investigation — partial checkpoint

Status: INCOMPLETE / investigation continues; do not treat as root-cause-complete. Scope: report only. Main pinned `09b14da75d7b05a5f3a158b809ef8cbac45e1021`; registration #1025 open exact head `ac68d9373b4a140af43d5f79ec36d4ed4fceda7e`; #1023 open `1c4faca3c595b90e993225ada3ed76630df1c5ab`, #1024 open `96eaa5517c19c9efdbc30ab447ea63cf432efc58`. No shared board, source, queue, production or schedules changed. Task read from exact registration head; project rules and routes from main. All local times below are Europe/Samara (UTC+4).

## Findings independently checked against committed JSON

The actual browser selector `web/progressive-personalization-ui.js::selectCatalogItems` uses validated `purchase_v3_view.catalog_items`; `catalogAddedTime` uses that card's `catalog_added_at_utc`. It is not necessarily the same value as top-level `items`: for Armored Princess the two timestamps differ by about 1–2 seconds. Earlier director observations referred to top-level values. Do not equate the two layers or assume a live browser deployment merely from commit presence.

| producer commit | commit time SAMT | V3 game:3170 | V3 date UTC |
|---|---|---|---|
| c88eceedd1d56bda8b00e6f04efd208281cceac9 | 29 Dec 01:06:12 | rank 25, Sub_39993 | 2026-12-28T21:03:18.857326+00:00 |
| 7f88b45e88435c0a4d751d020c09b9b6c01f1679 | 29 Dec 08:20:40 | rank 25 | same |
| 9ee8cd5d2fa0df9051f40052160b662efe87fff0 | 29 Dec 08:31:00 | rank 25 | same |
| 4eaf128bd348d80f9df4803baf5a7eab1a9cddb5 | 29 Dec 08:58:11 | rank 25 | same |
| 4916c62f42803eef10b1a45a115e9afa1c82f985 | 29 Dec 22:48:33 | absent; 100 V3 rows | — |
| ee64df648f586fe3f90650d2f66757edfb86c7dc | 30 Dec 01:03:02 | rank 25, Sub_39993 | 2026-12-29T21:00:45.462195+00:00 |

Main first-parent corresponding merge commits are `8c72fb9d3`, `c949863b1`, `8590e8a80`, `0805bb0db`, `6cd3ef73e`, `09b14da75`. Commit times are not proven site deployment times. The dates themselves translate to 29 Dec 01:03:18.857 and 30 Dec 01:00:45.462 SAMT. The director's top-level dates 21:03:20.107374Z and 21:00:46.341782Z were independently confirmed, but are not the V3 card dates. The exact deployed artifact and live availability window remain unverified.

`game:3170` is Armored Princess, distinct from `game:25900` The Legend. Selected offer `Sub_39993` is King's Bounty: Collector's Pack, containing 3170, 25900, 63910, 203350 and DLC 203358. All ownership in displayed inventory is unknown. The Legend also appears as anchor of `Bundle_79184`, not the same offer. Both before/after selected pack snapshots have 85% discount and end 2027-01-04T18:00Z; these match but do not prove uninterrupted sale. 4eaf score 47.5982 (anchor 28.35, additional 7.4583, history 4, rarity 4.0556, price 3.7343, other components 0); ee64 score 47.5416 (anchor 28.35, additional 7.4583, history 4, rarity 4, price 3.7333, others 0). Snapshot 4916 rank 100 score 44.7628; hypothetical reuse of the earlier score would outrank it, but that is not evidence that the offer was eligible or had that score at 4916.

Both 4eaf and 4916 have source observation hash `622e8acbc662fb75b57a94303e1a94d491339910a39179ae5a7dbd7a8066765b`, status available, and 100 cards, but differ in computation counts: offers 8134→8124, scored 4547→4616, winners 1111→1161. Thus the absence cannot responsibly be explained as a proven fall below rank 100, a new sale, expiry, or a stale source based on these fields alone. The producer's parent `63efdea11a5ad03f8f29f9e59a30cdd14580de3e` ingested Deep Lite results, but causal connection is unproven. Exact candidate/eligibility/filter trace is still required.

The `data/cache/deep_lite_state.json` row for App 3170 has item ID `082427b58b9af7a848f3969ac4fa86d6499ef12c928c5ffb367efcd3398be5c8`, fit, accepted 2026-12-12T16:59:45.332538+00:00, in each inspected pin 4eaf, 63ef, 4916 and ee64. This is not a receipt-level proof that no other analysis was repeated; exact accepted receipts and compatibility remain to check.

## Date mechanism and bounded census

`scripts/build_final_visual_payload.py::project_v3_catalog` retains the previous card's date for the same anchor ID and assigns the present build time when absent from the previous snapshot. `stamp_catalog_added_dates` does similar for its own membership, recovering missing date only for IDs still in the preceding membership. Therefore the field describes start of the *current observed membership run*, not first ever appearance or confirmed beginning of a sale. This explains the new date after the committed absence, conditional on the previous snapshots actually being the producer inputs. Verify exact producer history and deploy proof before asserting the live boundaries.

Comparing V3 anchor IDs only at 4eaf→4916→ee64: three were present, absent, present, and all got a new card date: game:3170 King's Bounty: Armored Princess; game:108710 Alan Wake; game:223470 POSTAL 2. Each changed from 2026-12-28T21:03:18.857326Z to 2026-12-29T21:00:45.462195Z. This is a bounded census of membership-date resets, not proof of uninterrupted sale for each or a project-wide count. In these transitions, respectively 3 removed/3 added and 3 removed/3 added. Earlier c88→7f and 7f→9e have identical membership; 9e→4e has one removed and one added. Other periods and candidate causes were not examined.

## Product choices for director / owner

1. First observed appearance of anchor: retain a durable first-seen date across disappearance and return; disclose historical coverage as earliest *verified* observation, never claim true first-ever with incomplete archive. Preserve existing dates as separate current-membership field; unknown when unsupported.
2. Same sale episode: key dates to independently established offer/sale identity and observed continuity; an evidence gap has unknown continuity, rather than automatically old or new. Different pack/anchor identity needs explicit migration rules.
3. Genuine new sale: require evidence of a distinct episode and earliest verified observation, not a top-100 return or unchanged end date alone. Unknown sorts consistently and is not filled with a fabricated date.

No product choice or visual change is made here. Keep prior data and price history immutable, use an existing GitHub-owned producer rather than introducing a second writer or new recurring worker, define bounded backfill and provenance for each row, and test continuous membership, absence/reentry, changed offer, partial/missing data, sale continuity unknown, invalid date, V3 vs top-level, and stable sorting. #1024 operates Deep Lite repeat and top-100 bundle priority; a future date policy should coordinate with it without changing queue rules, and decide whether its input includes the same verified V3 cards. Contract/ownership preflight required before implementation. This is a proposal only, not a code authorization.

## Outstanding acceptance work

Trace every input and ranking filter at 4916, candidate/score/suppression, compare exact source and sale evidence, prove or rule out substitutions, review accepted receipts, check deployment and bounded historical/source failure states, and determine any additional impacts. No claim that all hypotheses were excluded. No tests run: report-only read-only inspection. The work is not complete.
