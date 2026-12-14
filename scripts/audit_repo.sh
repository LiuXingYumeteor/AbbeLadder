#!/usr/bin/env bash
# 提交前审计：把"会进入仓库的东西"列出来，任何一条触发规则就退出非零。
#
#   ./scripts/audit_repo.sh          # 审核工作区（未 git init 也能跑）
#   ./scripts/audit_repo.sh --staged # 只审核已 git add 的内容（推荐）
#
# 规则：
#   1. data/ 下除 .gitkeep 外一律禁止（GT 泄露）
#   2. runs/、日志、__pycache__、*.pyc 禁止
#   3. 单文件 > 50MB 警告（GitHub 单文件硬上限 100MB）
#   4. 总大小 > 100MB 警告
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
MODE="${1:-worktree}"

bad=()
warn=()
if [ "$MODE" = "--staged" ] && git rev-parse --git-dir >/dev/null 2>&1; then
  mapfile -t files < <(git diff --cached --name-only --diff-filter=ACMR)
  echo "[audit] mode=staged  n=${#files[@]}"
else
  mapfile -t files < <(find . -type f \
    -not -path "./.git/*" -not -path "./runs/*" -not -path "./data/*" \
    -not -path "*/__pycache__/*" | sed 's|^\./||' | sort)
  echo "[audit] mode=worktree n=${#files[@]}"
fi

total=0
for f in "${files[@]}"; do
  [ -f "$f" ] || continue
  sz=$(stat -c%s "$f")
  total=$((total + sz))
  case "$f" in
    data/*)      [ "$f" = "data/.gitkeep" ] || bad+=("$f  (data/ 禁止入库)") ;;
    runs/*)      bad+=("$f  (runs/ 禁止入库)") ;;
    *.log)       bad+=("$f  (日志禁止入库)") ;;
    *.pyc|*__pycache__*) bad+=("$f  (Python 缓存禁止入库)") ;;
    .env|*.pem|*id_rsa*|*.key) bad+=("$f  (疑似密钥/凭据)") ;;
  esac
  if [ "$sz" -gt $((50 * 1024 * 1024)) ]; then
    warn+=("$f  ($(numfmt --to=iec "$sz") > 50MB)")
  fi
done

printf "[audit] 总大小: %s\n" "$(numfmt --to=iec "$total")"
if [ "$total" -gt $((100 * 1024 * 1024)) ]; then
  warn+=("仓库总量 $(numfmt --to=iec "$total") > 100MB")
fi

if [ ${#warn[@]} -gt 0 ]; then
  printf '\n[audit] 警告:\n'; printf '  - %s\n' "${warn[@]}"
fi

if [ ${#bad[@]} -gt 0 ]; then
  printf '\n[audit] 禁止项（必须移除后才能提交）:\n'; printf '  ✗ %s\n' "${bad[@]}"
  exit 1
fi

echo "[audit] OK：没有禁止项，可以提交"
