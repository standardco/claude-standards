#!/usr/bin/env bash
# Check a newsletter folder: a draft with --draft, or the final page before handover.
#
#   check_page.sh [--draft] <folder containing index.html> [screenshot_dir]
#
# --draft accepts placeholder images (from placeholder.sh) with a warning, for a private draft
# reviewed before the screenshots arrive. Without it, any placeholder still in use fails the check.
#
# Reports: placeholders left in index.html or README.md, images that are referenced but missing,
# files in img/ that are not used (an uncropped original there would be published), oversized images,
# contents links with no matching section, a missing or invalid roadmap block, placeholder images,
# and email addresses in the page or README.
# If Google Chrome is installed, also captures the WHOLE page at desktop (1280px) and mobile (500px)
# width and, with ffmpeg, splits each into numbered parts (desktop-1.png, desktop-2.png, ...) in
# screenshot_dir (default: a check-shots folder beside the page folder, so it is never published with
# it; delete it before handover). Look at every part.
set -uo pipefail

draft=0; args=()
for a in "$@"; do if [ "$a" = "--draft" ]; then draft=1; else args+=("$a"); fi; done
set -- "${args[@]+"${args[@]}"}"
dir=${1:?usage: check_page.sh [--draft] <folder> [screenshot_dir]}
dir=$(cd "$dir" && pwd) || exit 1   # Chrome needs an absolute file:// URL
page="$dir/index.html"
[ -f "$page" ] || { echo "No index.html in $dir" >&2; exit 1; }
shots=${2:-$dir/../check-shots}
mkdir -p "$shots"; shots=$(cd "$shots" && pwd)
problems=0

# Ignore HTML comments: the template's optional patterns reference images and sections a page may not use.
live=$(perl -0pe 's/<!--.*?-->//gs' "$page")

for f in "$page" "$dir/README.md"; do
  [ -f "$f" ] || continue
  if [ "$f" = "$page" ]; then left=$(grep -o '{{[^}]*}}' <<< "$live" | sort -u)
  else left=$(grep -o '{{[^}]*}}' "$f" | sort -u); fi
  if [ -n "$left" ]; then echo "PLACEHOLDERS LEFT in $(basename "$f"):"; echo "$left" | sed 's/^/  /'; problems=1; fi
done

refs=$(grep -oE '(src|href)="img/[^"]+"' <<< "$live" | sed -E 's/.*"img\/([^"]+)"/\1/' | sed 's/%20/ /g' | sort -u)
while IFS= read -r f; do
  [ -n "$f" ] || continue
  [ -f "$dir/img/$f" ] || { echo "MISSING IMAGE: img/$f"; problems=1; }
done <<< "$refs"
if [ -d "$dir/img" ]; then
  for f in "$dir"/img/* "$dir"/img/.[!.]*; do
    [ -e "$f" ] || continue
    b=$(basename "$f")
    grep -qxF -- "$b" <<< "$refs" || { echo "UNUSED FILE (delete before handover): img/$b"; problems=1; }
    kb=$(du -k "$f" | cut -f1)
    [ "$kb" -gt 450 ] && echo "LARGE IMAGE: img/$b is ${kb}KB (re-export at 1500px wide, JPEG)"
  done
fi

ids=$(grep -oE ' id="[^"]+"' <<< "$live" | sed -E 's/ id="([^"]+)"/\1/')
for a in $(grep -oE 'href="#[^"]+"' <<< "$live" | sed -E 's/href="#([^"]+)"/\1/' | sort -u); do
  grep -qxF -- "$a" <<< "$ids" || { echo "BROKEN LINK: #$a has no matching section id"; problems=1; }
done

# Placeholder images: fine in a draft, never in the final page.
ph=""
while IFS= read -r f; do
  [ -n "$f" ] && [ -f "$dir/img/$f" ] && grep -q 'data-placeholder="true"' "$dir/img/$f" 2>/dev/null && ph="$ph  img/$f"$'\n'
done <<< "$refs"
if [ -n "$ph" ]; then
  if [ $draft -eq 1 ]; then echo "DRAFT: placeholder images still in use (fine for a draft, not for handover):"; printf '%s' "$ph"
  else echo "PLACEHOLDER IMAGES (replace them, or run with --draft for a review copy):"; printf '%s' "$ph"; problems=1; fi
fi

# Next year's run reads the roadmap from this block, so it must be valid JSON with the items in it.
ahead=$(perl -0ne 'print $1 if m{<script type="application/json" id="yir-ahead">(.*?)</script>}s' <<< "$live")
if [ -z "$ahead" ]; then
  echo "NO ROADMAP DATA: the yir-ahead block is missing, so next year's run can't check this year's promises."; problems=1
elif ! python3 -c 'import json,sys; d=json.load(sys.stdin); assert isinstance(d["year"],int) and d["items"] and all(i.get("title") for i in d["items"])' <<< "$ahead" 2>/dev/null; then
  echo "BAD ROADMAP DATA: the yir-ahead block isn't valid JSON with a year and at least one titled item."; problems=1
fi

emails=$(cat "$page" "$dir/README.md" 2>/dev/null | grep -oE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' | grep -vE '@[0-9]+x\.(png|jpe?g|webp|svg)$' | sort -u)
[ -n "$emails" ] && { echo "EMAIL ADDRESSES IN PAGE OR README (check they belong there):"; echo "$emails" | sed 's/^/  /'; }

C="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
[ -x "$C" ] || C=$(command -v google-chrome || command -v chromium || true)
if [ -n "$C" ]; then
  # The copy must sit beside index.html so the relative img/ paths resolve; the trap removes it even if
  # the run is interrupted, so it can't be published with the page.
  tmp="$dir/._check.html"
  trap 'rm -f "$tmp"' EXIT
  FF=$(command -v ffmpeg || echo /opt/homebrew/bin/ffmpeg)
  FP=$(command -v ffprobe || echo /opt/homebrew/bin/ffprobe)
  # Strip lazy loading and any animation so the capture shows the final state,
  # and have the page report its own height so the whole page can be captured.
  sed -e 's/ loading="lazy"//g' -e 's#</body>#<style>*{animation:none!important}</style><script>addEventListener("load",()=>{document.title="H"+document.documentElement.scrollHeight})</script></body>#' "$page" > "$tmp"
  for view in desktop:1280 mobile:500; do
    name=${view%%:*} width=${view##*:}
    h=$("$C" --headless=new --disable-gpu --virtual-time-budget=5000 --window-size=${width},1000 --dump-dom "file://$tmp" 2>/dev/null \
        | grep -o '<title>H[0-9]*' | grep -o '[0-9]*$' || true)
    [ -n "$h" ] || { h=9000; echo "WARNING ($name): page height unknown, assumed 9000px; the bottom may be missing"; }
    [ "$h" -gt 16000 ] && { echo "WARNING ($name): page is ${h}px tall; only the top 16000px is captured"; h=16000; }
    rm -f "$shots/$name"-*.png
    "$C" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=5000 \
      --window-size=${width},${h} --screenshot="$shots/$name-full.png" "file://$tmp" >/dev/null 2>&1
    if [ ! -s "$shots/$name-full.png" ]; then echo "SCREENSHOT FAILED ($name): Chrome produced no image."; problems=1; continue; fi
    if [ ! -x "$FF" ] || [ ! -x "$FP" ]; then
      echo "SCREENSHOT NOT SPLIT ($name): $shots/$name-full.png is one ${h}px image, too tall to review. Install ffmpeg (brew install ffmpeg) and re-run."
      problems=1; continue
    fi
    # Split into parts about 1800px tall, which are easy to view one at a time. Use the PNG's real height.
    read -r _ ih < <("$FP" -v error -show_entries stream=width,height -of csv=p=0 -i "$shots/$name-full.png" | tr , ' ')
    n=0; failed=0
    for ((top=0; top<ih; top+=1800)); do
      n=$((n+1)); part_h=$(( ih-top < 1800 ? ih-top : 1800 ))
      "$FF" -loglevel error -y -i "$shots/$name-full.png" -vf "crop=${width}:${part_h}:0:${top}" "$shots/$name-$n.png" || failed=1
    done
    if [ $failed -eq 1 ]; then echo "SPLIT FAILED ($name): kept $shots/$name-full.png"; problems=1; continue; fi
    rm -f "$shots/$name-full.png"
    echo "Screenshots ($name, ${width}px wide, page ${ih}px tall): $shots/$name-1.png ... $name-$n.png"
  done
else
  echo "Chrome not found; open index.html in a browser to check the layout."
fi

if [ $problems -ne 0 ]; then exit 2; fi
if [ -n "$ph" ]; then echo "OK FOR A DRAFT: placeholder images remain; label the page as a draft."
else echo "OK: no placeholders, missing or stray images, or broken links."; fi
