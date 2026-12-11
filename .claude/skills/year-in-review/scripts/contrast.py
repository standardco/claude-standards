#!/usr/bin/env python3
"""Check the token colour pairs the page uses against WCAG contrast, in light and dark mode.

    contrast.py <index.html>

Reads the light tokens from the first :root{...} block and the dark ones from the
:root[data-theme="dark"]{...} block, then prints every pair with its ratio. Exits 1
if any pair is under 4.5:1. Fix a failing --accent by darkening it (light mode) or
lightening it (dark mode) rather than swapping in another colour.
"""
import re
import sys

PAIRS = [  # (text, background, where it appears)
    ("--ink", "--bg", "body text"),
    ("--ink", "--paper", "body text on alternate stories"),
    ("--muted", "--bg", "captions and labels"),
    ("--muted", "--paper", "captions on alternate stories"),
    ("--accent", "--bg", "links, strip and survey figures"),
    ("--accent", "--paper", "links on alternate stories"),
    ("--accent", "--accent-soft", "contents hover"),
    ("--ink", "--accent-soft", "callout text"),
    ("#ffffff", "--brand", "masthead and outlook headings"),
    ("--on-brand-muted", "--brand", "masthead and outlook text"),
    ("--on-brand-accent", "--brand", "card labels and the lead figure"),
    ("--on-brand-muted", "--brand-deep", "footer text"),
]


def tokens(block):
    return dict(re.findall(r"(--[\w-]+)\s*:\s*(#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3}))\b", block))


def lum(hexcol):
    h = hexcol.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    css = open(sys.argv[1], encoding="utf-8").read()
    light = re.search(r":root\s*\{(.*?)\}", css, re.S)
    dark = re.search(r':root\[data-theme="?dark"?\]\s*\{(\s*color-scheme\s*:\s*dark.*?)\}', css, re.S)
    if not light:
        sys.exit("No :root{...} block found.")
    system = re.search(r":root:not\(\[data-theme=\"?light\"?\]\)\s*\{(\s*color-scheme\s*:\s*dark.*?)\}", css, re.S)
    failed = 0
    if bool(dark) != bool(system):
        print("MISMATCH: only one of the two dark blocks is present.")
        failed = 1
    elif dark and tokens(dark.group(1)) != tokens(system.group(1)):
        print("MISMATCH: the two dark blocks differ; dark mode will look different depending on how it was chosen.")
        failed = 1
    dark = dark or system
    modes = {"light": tokens(light.group(1))}
    modes["dark"] = {**modes["light"], **(tokens(dark.group(1)) if dark else {})}
    for mode, t in modes.items():
        print(f"{mode}:")
        for fg, bg, where in PAIRS:
            fgv, bgv = t.get(fg, fg), t.get(bg, bg)
            if not (fgv.startswith("#") and bgv.startswith("#")):
                print(f"  ??    {fg} on {bg}: token not found")
                failed = 1
                continue
            r = ratio(fgv, bgv)
            ok = r >= 4.5
            failed |= not ok
            print(f"  {'ok  ' if ok else 'FAIL'}  {r:5.2f}:1  {fg} on {bg} ({where})")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
