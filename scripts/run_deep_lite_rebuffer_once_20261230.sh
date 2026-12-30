#!/usr/bin/env bash
# One owner-attested operation, using the existing canonical writer only.
# Re-preview on unrelated main advancement only, never replay a stale plan.
set -euo pipefail
: "${GITHUB_SHA:?reviewed workflow event SHA required}"
: "${RUNNER_TEMP:?runner scratch required}"
[[ "${DEEP_LITE_PRUNE_DELIVERY_PAUSED:-}" == 1 ]] || exit 2
[[ "$(git rev-parse HEAD)" == "$GITHUB_SHA" ]]
[[ -z "$(git status --porcelain --untracked-files=no)" ]]
scratch="$(mktemp -d "$RUNNER_TEMP/deep-lite-rebuffer.XXXXXX")"
trap 'rm -rf "$scratch"' EXIT
policy_paths=(
  scripts config
  .github/workflows/deep-lite-rebuffer-once-20261230.yml
  reviews/worker_reports/deep-lite-six-month-top100-queue-20261229-01-approved-prune.json
)
protected_paths=(
  data/ai_inbox/deep_lite/results
  data/quarantine/deep_lite/results
  data/cache/deep_lite_state.json
  data/cache/deep_lite_ingest_report.json
)
fetch_main() {
  git fetch origin main:refs/remotes/origin/main >&2
  git rev-parse refs/remotes/origin/main
}
safe_advance() {
  local base="$1" tip="$2" changes
  [[ "$base" != "$tip" ]] || return 1
  git merge-base --is-ancestor "$base" "$tip" || return 1
  git diff --quiet "$base" "$tip" -- "${protected_paths[@]}" || return 1
  changes="$(git log --full-history --format=%H "$base..$tip" -- "${protected_paths[@]}")" || return 1
  [[ -z "$changes" ]]
}
for attempt in 1 2 3; do
  # The job already owns the canonical concurrency slot here. Event SHA is
  # only reviewed-code ancestry, not the snapshot of changing production data.
  base="$(fetch_main)"
  git merge-base --is-ancestor "$GITHUB_SHA" "$base"
  git diff --quiet "$GITHUB_SHA" "$base" -- "${policy_paths[@]}" || {
    echo "::error::reviewed migration code/config changed; new review required"
    exit 1
  }
  git checkout --detach "$base"
  echo "DEEP_LITE_REBUFFER_PREVIEW attempt=$attempt base=$base"
  python scripts/deep_lite_rebuffer_once_20261230.py manifests > "$scratch/never-started"
  args=()
  while IFS= read -r mid; do args+=(--never-started "$mid"); done < "$scratch/never-started"
  python scripts/ingest_deep_lite.py --prune-preview \
    --rebuffer-keep 9f8303ad26982372e296ad8ec4550f271eacfcb01b4f450faa74f639d6e19756 \
    "${args[@]}" > "$scratch/rebuffer.json"
  python scripts/deep_lite_rebuffer_once_20261230.py validate "$scratch/rebuffer.json" "$base"
  git diff --exit-code
  tip="$(fetch_main)"
  if [[ "$tip" == "$base" ]]; then
    if bash scripts/persist_deep_lite.sh --prune-plan "$scratch/rebuffer.json"; then
      # Never attempt another mutation after success, even if readback fails.
      tip="$(fetch_main)"
      python scripts/deep_lite_rebuffer_once_20261230.py readback "$scratch/rebuffer.json" "$base" --tip "$tip"
      exit 0
    fi
    tip="$(fetch_main)"
  fi
  # Require proof of unrelated, monotonic advancement: no change (even a
  # transient committed change) to reservation/receipt/state paths. A
  # successful or ambiguous migration cannot be re-applied here.
  if ! safe_advance "$base" "$tip" || [[ "$attempt" == 3 ]]; then
    echo "::error::migration stopped; no safe fresh preview available"
    exit 1
  fi
  echo "::warning::main advanced without any protected-path writes; recomputing a new exact preview"
done
