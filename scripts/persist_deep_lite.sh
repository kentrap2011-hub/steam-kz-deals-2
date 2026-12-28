#!/usr/bin/env bash
# GitHub-owned canonical transaction. Run from a checkout of this repository.
# Use a disposable worktree: never reset/rebase a caller's checkout or reuse stale output.
set -euo pipefail
prune_args=()
if [[ $# != 0 ]]; then
  [[ $# == 2 && "$1" == "--prune-plan" ]] || exit 2
  [[ "${DEEP_LITE_PRUNE_DELIVERY_PAUSED:-}" == 1 ]] || {
    echo "::error::operator must pause exclusive Deep Lite delivery before prune"
    exit 2
  }
  prune_args=(--prune-plan "$(realpath "$2")")
fi
scratch="$(mktemp -d)"
work="$scratch/main"
cleanup() {
  git worktree remove --force "$work" >/dev/null 2>&1 || true
  rm -rf "$scratch"
}
trap cleanup EXIT
git config user.name "steam-kz-bot"
git config user.email "steam-kz-bot@users.noreply.github.com"
fetch_main() {
  git fetch origin main:refs/remotes/origin/main >&2
  git rev-parse refs/remotes/origin/main
}
for attempt in 1 2 3; do
  base="$(fetch_main)"
  git worktree add --detach "$work" "$base"
  (
    cd "$work"
    # Check activation on every new base, not on the original event SHA.
    active="$(python - <<'PY'
import json
from pathlib import Path
x = json.loads(Path("config/deep_lite_contract.json").read_text(encoding="utf-8"))
if x.get("contract") != "DEEP-LITE-V1":
    raise ValueError("unexpected Deep Lite contract")
print("true" if x.get("status") == "production_active" and x.get("active") is True else "false")
PY
)"
    if [[ "$active" != true ]]; then
      echo "Deep Lite inactive"
      exit 0
    fi
    python scripts/ingest_deep_lite.py --live-build "${prune_args[@]}"
    # Preserve the last actual intake report on a queue-only refresh.
    if compgen -G 'data/ai_inbox/deep_lite/results/*.json' >/dev/null ||
       [[ ! -f data/cache/deep_lite_ingest_report.json ]]; then
      python scripts/ingest_deep_lite.py --live-ingest
    fi
    for path in \
      data/production/pre_ai/deep_lite_work.json \
      data/cache/deep_lite_state.json \
      data/cache/deep_lite_ingest_report.json \
      data/ai_inbox/deep_lite/results \
      data/quarantine/deep_lite/results; do
      if [[ -e "$path" ]] || [[ -n "$(git ls-files -- "$path")" ]]; then
        git add -A -- "$path"
      fi
    done
    if ! git diff --cached --quiet; then
      git diff --cached --check
      git commit -m "data(deep-lite): ingest independent exact-bound one-pass results"
    fi
  )
  candidate="$(git -C "$work" rev-parse HEAD)"
  if [[ "$candidate" == "$base" ]]; then
    tip="$(fetch_main)"
    if [[ "$tip" == "$base" ]]; then
      echo "Deep Lite exact canonical state unchanged"
      exit 0
    fi
  elif git -C "$work" push origin HEAD:refs/heads/main; then
    echo "Deep Lite canonical transaction persisted"
    exit 0
  else
    tip="$(fetch_main)"
    # A transport error may occur after the server accepted the commit.
    if git merge-base --is-ancestor "$candidate" "$tip"; then
      echo "Deep Lite canonical transaction confirmed on remote"
      exit 0
    fi
    if [[ "$tip" == "$base" ]]; then
      echo "::error::Deep Lite push failed without a concurrent main update"
      exit 1
    fi
  fi
  if [[ ${#prune_args[@]} != 0 ]]; then
    echo "::error::main advanced during reserved prune; obtain fresh reviewed plan"
    exit 1
  fi
  if ! git merge-base --is-ancestor "$base" "$tip"; then
    echo "::error::Deep Lite main history changed non-monotonically"
    exit 1
  fi
  git worktree remove --force "$work"
  if [[ "$attempt" == 3 ]]; then
    echo "::error::Deep Lite canonical main write failed after 3 attempts"
    exit 1
  fi
  echo "::warning::main advanced; rebuilding Deep Lite from current canonical inputs (attempt $((attempt + 1))/3)"
done
