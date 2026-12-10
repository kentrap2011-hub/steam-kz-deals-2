# Minimum CI — Deep Lite change (owner decision 2026-12-10)

Scope: **CI, not runtime acceptance or analyst duties**. The previously approved permanent analyst-only rule is separate. This correction restores runtime checks and the analyst prompt to their prior source-candidate version; no production workflow, schedule or scoring changes are made here.

## Remaining substantive CI and why

| Retained check or family | Concrete failure it detects |
|---|---|
| Exact PR diff and ownership-subtree scope decision; scope regression (test_deep_lite_ci_scope.py) | A PR also changes Dossier eligibility or the task registry, but a broad "Deep Lite" label would skip its relevant tests. Unknown/missing proof retains full coverage. |
| Canonical ownership validation (validate_execution_ownership.py) | A future edit accidentally gives a semantic worker permission to write production state or create a schedule. |
| Backlog actual disposition (validate_backlog_dispositions.py) | A real outstanding task is deleted from BACKLOG without a completed/cancelled/active record. No need to rerun validator unit tests for an unrelated change. |
| Changed Deep Lite source/direct consumer syntax | A Python syntax error prevents the writer or site from starting. |
| Historical/current acceptance (test_deep_lite_last_accepted.py) | A game analyzed against a changed Dossier/profile is incorrectly credited to the current sale, or an old valid rating disappears. |
| Actual original six-game archived replay (test_deep_lite_archived_replay.py / test_deep_lite.py) | A schema/anchor change accepts five of six or loses real historical results; a reversed interval produces invalid points. |
| Legacy accepted Dossier compatibility (test_deep_lite_legacy_compatibility.py) | A previously valid old accepted Dossier becomes unreadable, or changed/expired evidence is accepted as exact. |
| RESUME journal and bridge tests (test_deep_lite_resume.py, test_deep_lite_resume_bridge.cjs, test_deep_lite_resume_direct.cjs) | Reopen a journal after interruption and lose already saved evidence/order, or the compatibility path sends it twice. The shared bridge still supports original inputs. |
| Reserved assignment/delivery (test_deep_lite_reserved_batches.py, test_deep_lite_reserved_delivery.cjs) | 12/40 resume starts again from game 1; submitted A appears again before acceptance; B overlaps A; a fabricated manifest passes intake. |
| Git writer conflict/persistence (test_deep_lite_persistence.py and shell syntax) | Concurrent update of main loses saved analysis or overwrites updated prices. |
| Current source projection and shared anchors (existing read-only live work step) | A malformed compact work file binds the wrong profile or drops anchors; the wrong game list is sent. |
| PASS2 core and Dossier integration (test_progressive_pass2.py, test_progressive_pass2_integration.py) | New Deep Lite code/ownership change accidentally interferes with upstream accepted Dossier/legacy eligibility and downstream state. |
| Site publication resilience (test_site_publication_resilience.py) | One malformed card prevents other cards from appearing. |
| Current statistics (test_site_v3_statistics.py) | The displayed accepted and pending counts no longer add up to the issued scope. |
| Visual routing and failure isolation (test_progressive_visual_activation_routing.py, test_commercial_dossier_failure_isolation.py) | A quarantined or invalid semantic item becomes authoritative, or its failure erases unrelated valid commercial offers. |
| Personalization, UI provenance and profile dates (test_progressive_personalization.py, progressive-personalization-ui.test.js, test_progressive_profile_content_dates.py; one site run) | Current and historical scores are swapped, an accepted score disappears, or the UI shows the wrong profile/assessment status. |
| Card explanation and priority ranking (test_card_explanation_policy.py, validate_priority_ranking.py) | An unrelated explanation or incorrect rank is published after a semantic handoff. |
| V3 publication (test_purchase_v3_publication.py) | A buyer sees an inconsistent score/rank or a historical assessment incorrectly used as current. |
| One actual site build and actual saved visual assertions + 420s budget | Site builds a stale/incorrect score or takes so long that updates fail. Already-validated status build is not fully validated again in the very next command. |

Existing aggregate required check status names stay; they are not silently removed from branch protection.

## Omit on a proved Deep Lite-only code delta

- Dossier V3 inactive batch, inactive issue, old-six strict sandbox and separate Dossier V3 producer/adapter suites: they exercise independent code/modes not changed; Deep Lite's actual accepted Dossier compatibility remains in its own CI.
- Task registry/site tasks checks: no task registry, task file or registry/UI code changed.
- Dossier V1 manual authorization, Russian translation, and independent deployment-dispatch/authority regressions: no relevant contracts or production workflow changes.
- Old PASS1/PASS2 writer, async traversal, frozen-start, legacy score/explainability/accounting matrix and old-profile-pin/legacy suites: unchanged paths; retain PASS2 core and Dossier integration plus Deep Lite's own exact profile/score tests.
- Duplicate progressive personalization, UI provenance, visual routing, profile date, freshness/ownership checks from overlapping suites. The relevant site/provenance assertions run in the site suite; full unrelated routes retain their original checks.
- Dossier manual-work census repeated inside Deep Lite, commercial collector shadow test, unchanged purchase UI preview and separate giveaway/description/deploy helpers. V3 publication and real visual integration remain.
- Copy/readback/upload of historical pilot audit files after the existing archived replay has already executed and checked the real six-game result. The actual pilot test and rank assertions remain; full route retains audit artifacts.
- Standalone full status rebuild/validation immediately after the validated site status write. The later actual saved visual assertions remain.

These reductions do not skip a failed relevant test, raise a budget, use PR title/number, suppress mandatory job statuses or disable all CI. Scope requires exact PR checkout/diff, a Deep Lite source change, only explicit Deep Lite/CI companion paths, and structural equality of the entire shared ownership contract outside the Deep Lite subtree. Any unknown, shared or non-PR change runs full suites. The scope test itself runs in the existing PASS2 scope lane.

No unrelated repository-wide CI audit is claimed. This is the current Deep Lite PR and future proved equivalent source scope; other subsystems retain their checks until their own actual change is considered.

The Deep Lite-only scope helper is isolated in `scripts/deep_lite_ci_scope.py`; shared `ci_validation_scope.py` is unchanged. This avoids launching the purchase collector and inactive Research Notes V2 suites merely because the shared scope file changed.
