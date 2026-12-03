#!/usr/bin/env bash
# Called only by existing GitHub-owned serialized Dossier writer jobs.
set -euo pipefail
test "${GITHUB_REPOSITORY:-}" = "kentrap2011-hub/steam-kz-deals-2"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
for attempt in 1 2 3; do
  test -z "$(git status --porcelain --untracked-files=all)"
  git fetch origin main
  git checkout -B main origin/main
  python scripts/build_dossier_v3_manual_work.py
  path=data/production/pre_ai/dossier_v3_manual_work.json
  if [ ! -f "$path" ]; then exit 0; fi
  guard=data/production/pre_ai/dossier_v3_manual_external_eligibility.json
  git add -- "$path"
  if [ -f "$guard" ]; then git add -- "$guard"; fi
  if git diff --cached --quiet; then exit 0; fi
  git diff --cached --check
  git commit -m "data(v3): refresh manual Dossier priority projection"
  if git push origin HEAD:refs/heads/main; then exit 0; fi
  echo "::warning::main moved; rebuild projection from latest canonical state"
done
echo "::error::V3 manual work projection push failed after bounded retry"
exit 1
