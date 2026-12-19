#!/usr/bin/env bash
# Install the split slider into any site folder.
# Usage: install.sh <dest-dir> [--html page.html]
#   <dest-dir>      where split-slider.css / split-slider.js are copied (e.g. ./public/assets)
#   --html FILE     also add the <link> and <script> tags to FILE (once, idempotent)
set -Eeuo pipefail
HERE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
T="$HERE/../templates"
DEST="${1:-}"; [[ -n "$DEST" ]] || { echo "usage: install.sh <dest-dir> [--html file.html]"; exit 1; }
shift || true
HTML=""
while [[ $# -gt 0 ]]; do case "$1" in --html) HTML="${2:-}"; shift 2;; *) echo "unknown: $1"; exit 1;; esac; done

mkdir -p "$DEST"
cp "$T/split-slider.css" "$T/split-slider.js" "$DEST/"
echo "copied -> $DEST/split-slider.{css,js}"

if [[ -n "$HTML" ]]; then
  [[ -f "$HTML" ]] || { echo "no such file: $HTML"; exit 1; }
  if grep -q "split-slider.css" "$HTML"; then echo "tags already in $HTML"; exit 0; fi
  REL="$(python3 -c 'import os,sys;print(os.path.relpath(sys.argv[1],os.path.dirname(os.path.abspath(sys.argv[2]))))' "$DEST" "$HTML")"
  python3 - "$HTML" "$REL" <<'PY'
import sys,re
f,rel=sys.argv[1],sys.argv[2]
s=open(f,encoding="utf-8").read()
link=f'<link rel="stylesheet" href="{rel}/split-slider.css">\n'
scr=f'<script src="{rel}/split-slider.js"></script>\n'
s=s.replace("</head>",link+"</head>",1) if "</head>" in s else link+s
s=s.replace("</body>",scr+"</body>",1) if "</body>" in s else s+scr
open(f,"w",encoding="utf-8").write(s)
PY
  echo "tags added to $HTML"
fi
