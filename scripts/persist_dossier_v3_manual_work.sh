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
  # The exact owner-authorized Dec 11 migration is a no-op on all other
  # snapshots/dates. It shares this existing serialized writer and FF push.
  # The grant binds historical Taste/family inputs; live bundle evidence remains independent.
  expansion=$(python scripts/build_taste_steam_review_dossier_work.py --apply-authorized-bundle-expansion)
  printf '%s\n' "$expansion"
  if grep -Fq '"mode": "expanded_authorized_bundle_scope"' <<< "$expansion"; then
    git add -A -- data/production/pre_ai/taste_steam_review_dossier_work.json \
      data/production/pre_ai/taste_steam_review_dossier_worker_index.json \
      data/production/pre_ai/taste_steam_review_dossier_worker_groups
    git diff --cached --check
    git commit -m "data(v3): expand exact December 11 Dossier bundle scope"
  fi
  python scripts/build_dossier_v3_manual_work.py
  path=data/production/pre_ai/dossier_v3_manual_work.json
  if [ ! -f "$path" ]; then exit 0; fi
  guard=data/production/pre_ai/dossier_v3_manual_external_eligibility.json
  git add -- "$path"
  if [ -f "$guard" ]; then git add -- "$guard"; fi
  if ! git diff --cached --quiet; then
    git diff --cached --check
    git commit -m "data(v3): refresh manual Dossier priority projection"
  fi
  # Pin the already committed projection. Publish both commits in one push.
  python scripts/build_dossier_v3_resume_ready.py
  git add -- data/production/pre_ai/dossier_v3_resume_ready.json
  if ! git diff --cached --quiet; then
    git diff --cached --check
    git commit -m "data(v3): publish GitHub-validated RESUME assignment"
  fi
  if git push origin HEAD:refs/heads/main; then exit 0; fi
  echo "::warning::main moved; rebuild projection from latest canonical state"
done
echo "::error::V3 manual work projection push failed after bounded retry"
exit 1
