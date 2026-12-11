#!/usr/bin/env bash
# Make the copy of a finished page that the Artifact tool publishes. Never edit that copy by hand:
# change index.html and run this again.
#
#   artifact_copy.sh <output folder> <stage folder>
#
# The Artifact tool wraps the page in its own document skeleton, so the copy drops <!DOCTYPE>, <html>,
# <head>, <body> and the charset and viewport metas, and keeps everything else (title, fonts, style,
# script, content). It also copies img/. Put the stage folder in the session's scratchpad: the tool only
# publishes files from the working directory or the scratchpad, wherever the output folder lives.
set -euo pipefail

[ $# -eq 2 ] || { sed -n '2,10p' "$0" >&2; exit 1; }
src=$(CDPATH= cd -- "$1" && pwd -P) || exit 1
[ -f "$src/index.html" ] || { echo "No index.html in $src" >&2; exit 1; }
parent=$(CDPATH= cd -- "$(dirname -- "$2")" 2>/dev/null && pwd -P) || { echo "The stage folder's parent must exist: $(dirname -- "$2")" >&2; exit 1; }
stage="$parent/$(basename -- "$2")"
case "$stage/" in "$src"/*) echo "The stage folder must be outside the output folder." >&2; exit 1 ;; esac
# Only ever write into an empty folder or one this script made, so a wrong path can't overwrite a site.
if [ -d "$stage" ] && [ -n "$(ls -A "$stage")" ] && [ ! -f "$stage/.artifact-stage" ]; then
  echo "$stage has other files in it; give an empty or new folder." >&2; exit 1
fi
[ -d "$src/img" ] && [ -n "$(find "$src/img" -type l)" ] && { echo "img/ contains symlinks; copy the real files in." >&2; exit 1; }
mkdir -p "$stage"; touch "$stage/.artifact-stage"

perl -0pe '
  s{<!DOCTYPE[^>]*>\s*}{}i;
  s{</?html\b[^>]*>\s*}{}gi;
  s{</?head\b[^>]*>\s*}{}gi;
  s{</?body\b[^>]*>\s*}{}gi;
  s{<meta\s+charset[^>]*>\s*}{}i;
  s{<meta\s+name="viewport"[^>]*>\s*}{}i;
' "$src/index.html" > "$stage/index.html"

rm -rf "$stage/img"
[ -d "$src/img" ] && cp -R "$src/img" "$stage/img"
perl -0ne 'exit(m{<(?:!DOCTYPE|/?html\b|/?head\b|/?body\b)}i ? 1 : 0)' "$stage/index.html" || { echo "Skeleton tags remain in $stage/index.html; check the source." >&2; exit 1; }
echo "$stage/index.html (+ img/, $(ls "$stage/img" 2>/dev/null | wc -l | tr -d ' ') files)"
