#!/usr/bin/env bash
# Crop a screenshot, optionally blank out parts of it, and save a web-sized JPEG.
#
#   crop.sh <input> <output.jpg> <x> <y> <width> <height> [output_width=1500] [--redact x,y,w,h[,colour]]...
#   crop.sh --size <image>            # print "width height"
#   crop.sh --pick <image> <x> <y>    # print the colour of one pixel as 0xRRGGBB (to match a redact box to its background)
#
# All coordinates are in the ORIGINAL image's pixels. Screenshots from a Retina Mac are larger than
# what you see on screen: work out the scale from --size and the size your image viewer reports.
# --redact boxes are also in original-image pixels and are painted before the crop. Use them to cover
# an email address or name in a nav bar you want to keep. Colour defaults to the pixel just left of the
# box, so the patch blends into a flat bar; pass a colour (0xRRGGBB or a name) to override.
# Uses ffmpeg, because macOS `sips --cropOffset` ignores the offset and always crops from the centre.
set -euo pipefail

FF=$(command -v ffmpeg || echo /opt/homebrew/bin/ffmpeg)
FP=$(command -v ffprobe || echo /opt/homebrew/bin/ffprobe)
if [ ! -x "$FF" ]; then
  echo "ffmpeg not found. Install it with: brew install ffmpeg" >&2
  exit 1
fi

die() { echo "$*" >&2; exit 1; }
whole() { for v in "$@"; do [[ $v =~ ^[0-9]+$ ]] || die "Coordinates and sizes must be whole pixels (got '$v'); round them."; done; }
size() { "$FP" -v error -show_entries stream=width,height -of csv=p=0 -i "$1" | tr , ' '; }
pick() {
  "$FF" -loglevel error -i "$1" -vf "crop=1:1:${2}:${3}" -frames:v 1 -f rawvideo -pix_fmt rgb24 - \
    | od -An -tx1 | tr -d ' \n' | sed 's/^/0x/'
}

case "${1:-}" in
  --size) size "$2"; exit 0 ;;
  --pick) pick "$2" "$3" "$4"; echo; exit 0 ;;
esac

if [ $# -lt 6 ]; then
  sed -n '2,13p' "$0" >&2
  exit 1
fi

in=$1 out=$2 x=$3 y=$4 w=$5 h=$6; shift 6
ow=1500
if [ $# -gt 0 ] && [ "${1#--}" = "$1" ]; then ow=$1; shift; fi
whole "$x" "$y" "$w" "$h" "$ow"
case "$out" in -*) die "Output name must not start with '-'." ;; esac
read -r iw ih < <(size "$in")

boxes=""
while [ $# -gt 0 ]; do
  [ "$1" = "--redact" ] || { echo "Unknown option: $1" >&2; exit 1; }
  [ $# -ge 2 ] || die "--redact needs x,y,w,h[,colour]"
  IFS=, read -r rx ry rw rh rc <<< "$2"
  whole "$rx" "$ry" "$rw" "$rh"
  [ $((rx + rw)) -le "$iw" ] && [ $((ry + rh)) -le "$ih" ] \
    || die "Redact box ${rw}x${rh}+${rx}+${ry} falls outside the ${iw}x${ih} image; check the scale."
  if [ -z "${rc:-}" ]; then
    if [ "$rx" -gt 2 ]; then px=$((rx - 3))
    elif [ $((rx + rw + 2)) -lt "$iw" ]; then px=$((rx + rw + 2))
    else die "Redact box spans the full width; pass a colour: --redact $rx,$ry,$rw,$rh,0xRRGGBB"; fi
    rc=$(pick "$in" "$px" "$((ry + rh / 2))")
  fi
  # Opaque colours only: an @alpha suffix would leave the covered text readable.
  [[ $rc =~ ^(0x[0-9A-Fa-f]{6}|[a-z]+)$ ]] || die "Redact colour must be 0xRRGGBB or a colour name, with no transparency (got '$rc')."
  boxes="${boxes}drawbox=x=${rx}:y=${ry}:w=${rw}:h=${rh}:color=${rc}:t=fill,"
  shift 2
done

if [ $((x + w)) -gt "$iw" ] || [ $((y + h)) -gt "$ih" ]; then
  echo "Crop box ${w}x${h}+${x}+${y} falls outside the ${iw}x${ih} image." >&2
  exit 1
fi
[ "$ow" -gt "$w" ] && ow=$w   # never upscale
mkdir -p "$(dirname "$out")"
"$FF" -loglevel error -y -i "$in" -vf "${boxes}crop=${w}:${h}:${x}:${y},scale=${ow}:-2" -map_metadata -1 -q:v 3 "$out"
read -r rw2 rh2 < <(size "$out")
echo "$out ${rw2}x${rh2} $(du -k "$out" | cut -f1)KB"
