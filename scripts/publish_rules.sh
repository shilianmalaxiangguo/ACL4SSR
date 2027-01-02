#!/usr/bin/env bash
# Run from a fresh Actions checkout, after validation. Never stage the entire tree.
set -euo pipefail
case "${1:-}" in
  personal)
    message='同步个人 AI 和 Twitter 分流规则'
    files=(Personal/rules/{AI_Rules,Twitter,Claude,AI,OpenAi}.list)
    ;;
  gfwlist)
    message='同步 GFWList 和 Mihomo 规则集'
    files=(Acl/fullgfwlist.acl Clash/Providers/{ProxyGFWlist,UnBan}.yaml
           Clash/Ruleset/{ProxyGFWlist,UnBan}.list)
    while IFS= read -r name; do
      [[ "$name" =~ ^[A-Za-z0-9_.-]+_(domain|ip)\.mrs$ ]] || exit 1
      files+=("Clash/mrs/$name")
    done < "$RUNNER_TEMP/mrs-files"
    (( ${#files[@]} > 5 )) || exit 1
    ;;
  *) printf 'Unknown ruleset\n' >&2; exit 2 ;;
esac

git diff --cached --quiet || { printf 'Unexpected staged files\n' >&2; exit 1; }
for file in "${files[@]}"; do
  if [[ ! -f "$file" || -L "$file" || ! -s "$file" ]]; then
    printf 'Missing or invalid output: %s\n' "$file" >&2
    exit 1
  fi
done
git add -- "${files[@]}"
git diff --cached --check
if git diff --cached --quiet; then
  printf '规则无变化，跳过提交。\n' | tee -a "$GITHUB_STEP_SUMMARY"
  exit 0
fi

git diff --cached --stat
git -c user.name='github-actions[bot]' -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
  commit -m "$message" -m 'Co-Authored-By: BaoCode <noreply@baocode.dev>'
# Reject a concurrent manual update. The next run checks the new master from scratch.
git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push origin HEAD:refs/heads/master
printf '已发布 [%s](%s/%s/commit/%s)。\n' "$(git rev-parse --short HEAD)" \
  "$GITHUB_SERVER_URL" "$GITHUB_REPOSITORY" "$(git rev-parse HEAD)" >> "$GITHUB_STEP_SUMMARY"
