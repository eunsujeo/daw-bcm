#!/usr/bin/env bash
# 팀 내부 공유 묶음: 첫 화면 + API 문서·API 흐름·F1 표 관계도와 그 문서들이 링크하는 파일.
# git이 추적하는 파일만 담고, docs 폴더 구조를 그대로 둔다(상대 링크 유지).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

FILES=(
  docs/share/index.html
  docs/api/index.html
  docs/api/flows.html
  docs/api/api.md
  docs/api/openapi.yaml
  docs/api/asyncapi.yaml
  docs/api/llms.txt
  docs/design/f1-tables.html
)
while IFS= read -r f; do FILES+=("$f"); done < <(git ls-files 'docs/design/sequences/*.md')

for f in "${FILES[@]}"; do
  git ls-files --error-unmatch "$f" > /dev/null 2>&1 || { echo "git 추적 파일 아님: $f" >&2; exit 1; }
  if [ -n "$(git status --porcelain -- "$f")" ]; then echo "커밋 안 된 변경 있음: $f" >&2; exit 1; fi
done

OUT="build/share/daw-bcm-docs-$(date +%Y%m%d).zip"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
git archive --format=tar HEAD -- "${FILES[@]}" | tar -x -C "$STAGE"

# 링크 점검: HTML의 상대 href·src가 묶음 안 파일을 가리키는지(외부 주소·# 앵커 제외)
fail=0
while IFS= read -r html; do
  dir="$(dirname "$html")"
  while IFS= read -r link; do
    target="${link%%#*}"; target="${target%%\?*}"
    [ -z "$target" ] && continue
    if [ ! -e "$STAGE/$dir/$target" ]; then echo "깨진 링크: $html -> $link" >&2; fail=1; fi
  done < <(grep -oE '(href|src)="[^"]*"' "$STAGE/$html" | sed -E 's/^(href|src)="//; s/"$//' | grep -vE '^(https?:|mailto:|data:|javascript:|#)' | sort -u)
done < <(cd "$STAGE" && find docs -name '*.html' | sort)
[ "$fail" -eq 0 ] || { echo "링크 점검 실패 — 묶음을 만들지 않음" >&2; exit 1; }
echo "링크 점검 통과"

mkdir -p build/share
rm -f "$OUT"
(cd "$STAGE" && zip -qr - docs) > "$OUT"
echo "$OUT"
unzip -l "$OUT"
