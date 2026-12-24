# Worker report — uncapped Steam ingest and owned offers before AI (2026-12-24)

Owner explicit instruction: remove 800 without replacement, fix owned games before personal analysis, create PR and verify CI. Base main d7fe5550ea5326a8b594bf3054de74ed3b97b8d3. Source-only. GitHub remains sole control plane; no workflow dispatch, scheduler, ranking, UI, DLC discovery, semantic cache or production data writes. Director retains merge authority.

## Evidence and implementation

* Frozen current source 2026-12-23T20:45:01.284042+00:00: 2796 offers, manifest complete, coverage 1.0, obsolete count-only flag true. Before change compact runtime QA refused the snapshot; prior proof was 464 offers. Removed count flag from both collectors, mailing projection/store cache, feed and store validators, machine policy and integrity contract. No replacement count gate. All remaining QA stays intact.
* Approved Steam store userdata snapshot dated 2026-12-05, 189 positive AppIDs and 53 PackageIDs; additive Steam API last success 2026-12-23T20:46:24.214023+00:00, response 48, coverage incomplete. Effective hash 5626c14a67e7dd0af0818daf8fd9642c20622da1ee9a3e810662ad69e2b0278c. Both App_1426210 and App_690640 present in owned evidence and frozen active metadata/rules/families as game taste subjects. Existing Purchase V3 exclusion happened too late; early family graph lacked ownership. Existing refresh precedes family graph, so no new API call needed.
* Exact positive base game AppID and package ID exclusion before graph formation. Source binding/count/keys recorded in graph. Mixed/unknown packages retained unless exact package ID known owned; no nonownership inference from absence. Existing V3 verified bundle-member analysis already excludes positively owned AppIDs separately. No historical Dossier/Deep cache or reservation mutation; previously issued fixed daily work remains governed by its existing immutable scope and next ordinary preparation uses updated inputs.

## Verified locally on pinned main inputs

85 retrieved files checked against exact repository blob SHA. Full feed integrity replay passes with 2796/2796 source and mailing rows, 56/19 chunks, old flag true; negative completeness and tampered-chunk tests fail closed. Family rebuild: 2796 source, 56 mechanical exclusions, 13 inactive offers, 37 owned offers (36 exact games + 1 exact package), 2690 remaining family member offers, 2686 taste subjects/families versus 2723 before; both exact controls absent from all family members and taste subjects. 8/8 family tests passed including frozen rebuild, invalid ownership, mixed package and exact identity. 104 policy invariants passed, taste semantics digest unchanged. Changed Python compilation passed. Discovery regression requires BeautifulSoup absent in local executor; PR CI installs it and runs the existing regression suite.

Residual: Steam API is positive evidence only, not comprehensive entitlement proof or automatic revocation reconciliation. No claim that current published site or already-frozen daily semantic assignment is updated until normal GitHub publication/rollover. PR CI exact HEAD must be checked before Director acceptance.

Status: source prepared; exact-HEAD CI and normal live activation not yet verified.
