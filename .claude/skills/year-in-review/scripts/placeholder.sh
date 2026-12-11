#!/usr/bin/env bash
# Write a labelled placeholder image, so the page can be built and reviewed before screenshots arrive.
#
#   placeholder.sh <output.svg> <width> <height> "<what goes here>"
#
# Writes an SVG at the final size, marked data-placeholder="true". check_page.sh fails while any
# placeholder is still referenced, unless it's run with --draft. SVG, not ffmpeg: Homebrew's ffmpeg
# has no drawtext filter.
set -euo pipefail

[ $# -eq 4 ] || { sed -n '2,8p' "$0" >&2; exit 1; }
out=$1 w=$2 h=$3 label=$4
[[ $w =~ ^[1-9][0-9]*$ && $h =~ ^[1-9][0-9]*$ ]] || { echo "Width and height must be whole pixels." >&2; exit 1; }
case "$out" in *.svg) ;; *) echo "Output must end in .svg" >&2; exit 1 ;; esac
label=$(printf '%s' "$label" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g')
# Fit the text on one line: about 0.6em per character, and no taller than a quarter of the image.
n=$(( ${#label} + 20 )); fs=$(( w * 10 / (n * 6) ))
[ $fs -gt $(( h / 4 )) ] && fs=$(( h / 4 )); [ $fs -lt 8 ] && fs=8
mkdir -p "$(dirname "$out")"
cat > "$out" <<SVG
<svg xmlns="http://www.w3.org/2000/svg" data-placeholder="true" width="$w" height="$h" viewBox="0 0 $w $h">
  <rect width="100%" height="100%" fill="#dfe3ea"/>
  <text x="50%" y="50%" fill="#4a5163" font-family="system-ui,sans-serif" font-size="$fs" text-anchor="middle" dominant-baseline="middle">Screenshot to come: $label</text>
</svg>
SVG
echo "$out ${w}x${h} (placeholder)"
