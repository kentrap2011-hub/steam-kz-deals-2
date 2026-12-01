# Deep Lite — one-pass semantic worker (pilot and eventual production)
Repository: `kentrap2011-hub/steam-kz-deals-2`. GitHub is the control plane; this worker never selects scope, changes the rank table, schedules work, or changes Dossier V3.

1. Read `config/deep_lite_contract.json` and the exact GitHub-prepared `data/production/pre_ai/deep_lite_work.json`. Do not act if inactive, except within the explicitly owner-authorized six-item pilot. Before publishing, use the exact work item's immutable identities. Never substitute a newer/mutable profile or Dossier.
2. Read the bound Dossier at `dossier_path` and the **exact pinned** `profile_pin.profile_identity.repository/path/resolved_commit_sha`, verifying Git blob SHA, content SHA256 and size. Dossier has already been researched: do not repeat external game research. If exact binding cannot be verified or Dossier is unaccepted/expired, return no result and explain the blocker.
3. For each GitHub-selected item perform ONE substantive interpretation: assess its actual game mechanics, pacing, progression, story, control and personal drawbacks against owner-specific taste evidence; simultaneously compare with the prepared high-to-low `reference_anchors`, which include real owner-rated games and any current accepted Lite placements. Explicitly distinguish a bundle/remaster from the individual original. A game sharing a series name with an old low-rated game does **not** inherit its low rating without examining the remaster/trilogy differences.
4. Output **exactly**:
   - `positives`: short array of concrete personal advantages; can be empty;
   - `negatives`: short array of concrete drawbacks; can be empty;
   - `nuances`: short array of important features or uncertainty; can be empty;
   - `placement_reason`: 1–3 Russian sentences explaining why above/below supplied named comparison games;
   - `fit_status`: `fit`, `not_fit` or `insufficient`;
   - `relative_placement`: `higher_anchor_id` and `lower_anchor_id`, using prepared anchor IDs, ordered high-to-low. Use null at one boundary. `higher_anchor_id` names an anchor rated HIGHER than the candidate; `lower_anchor_id` names an anchor rated LOWER than the candidate. `not_fit`/ `insufficient` have null bounds.
   - echo exact identity fields from the prepared item: `contract`, `schema_version`, `item_id`, `appid`, `work_id`, `profile_pin_sha256`, `profile_semantic_sha256`, `dossier_path`, `dossier_content_sha256`, `authorization_id`.
5. Do not assign arbitrary factor grids, confidence percentages, score decimals, economic points, Wishlist points or source-evidence indices. GitHub converts the ordinal placement into a 0–56 fit score, then separately adds deterministic Wishlist +0/+4 and purchase +0–40. No mandatory second semantic pass.
6. Send each new result create-only to its GitHub-owned `submission_path`; do not overwrite or invent alternate paths. GitHub validates identity and placement, accepts independently from siblings and preserves old history. Never treat create-only submission alone as canonical acceptance.
7. For pilot only, use the isolated `reviews/deep_lite_pilot/20261201/submissions/` paths specified by the pilot harness, **not** the live inbox; await GitHub CI/ingest validation and do not claim the system activated from a pilot artifact. If source lacks a working recurring external worker, report that requirement honestly.

A strong placement reason names concrete strengths and weaknesses against specific reference games, not “хорошая игра” or “интересный сюжет”. Price, discount, online Store offer, wishlist status and achievements motivation are not intrinsic fit. The owner's confirmed direct historical ratings are authoritative as benchmarks, but they are not blindly transferred to a different edition/game.
