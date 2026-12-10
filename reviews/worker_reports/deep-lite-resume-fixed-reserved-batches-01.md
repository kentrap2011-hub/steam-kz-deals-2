# Deep Lite RESUME immutable reserved batches — source implementation

- Task: direct owner-approved implementation of issue 943. Repository main base b845fb09edb3d80c03f79ec713485e09f44e613c.
- Verified: old Page archived; canonical report accepted all 12 old results without rejection. Existing writer serializes and uses non-force fresh-main transactions; ready work can share existing staged inbox directory without changing schedule.
- Changes: GitHub-issued immutable disjoint groups, pending exclusion by same-directory committed transport, terminal release, original historical proof, full-batch guard, exact Page resume and next-ready delivery, canonical owner approval rule and rationale. No runtime execution, live state/Page mutation, scoring or schedule change. Existing writer commits reservations with the existing atomic transaction; legacy work isolated.
- Validation: source regressions added to existing Deep Lite CI; actual exact-HEAD CI results not yet available at source submission. Live activation and first production batch not claimed. Before activation verify no new unresolved legacy Page; known 12-row legacy Page already archived and accepted.
- Status: source prepared, pending exact-head CI and director review. Next: review/merge through existing project gate, then existing normal writer path (no new schedule).

Owner clarification: CI-only reduction. Reverted the preceding unrelated runtime/analyst edits, kept earlier batch-common proof optimization and removed redundant site CI validation. Added exact-diff scope to existing CI; relevant tests retained, unrelated suites omitted only on proof; required status names unchanged, unknown scope full. See docs/deep_lite_minimum_checks.md with failure examples. Latest exact-head CI pending; no merge/production execution.

The scope helper and regression were isolated from the shared CI router to avoid triggering independent purchase and inactive Research Notes V2 suites.
