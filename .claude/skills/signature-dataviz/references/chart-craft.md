# Chart craft

## Contents
1. Chart forms menu
2. Annotation
3. Labels, axes and gridlines
4. Hero numbers
5. Library notes

---

## 1. Chart forms menu

Choose the form from the comparison the reader needs to make.

| The reader needs to see… | Instead of… | Try… |
|---|---|---|
| one series over time with a key moment | plain line | line + area tint + annotation at the moment |
| one series among many | multi-colour spaghetti lines | highlighted line in the accent, others thin grey ("one vs. the rest") |
| many series over time, each matters | one crowded chart | small multiples on a shared scale |
| change between two points across groups | clustered bars | slope chart or dumbbell (dot-to-dot) |
| ranking over time | line chart | bump chart |
| gap to a target or peer | bar + legend | bullet chart, or bar with a target tick |
| distribution / spread | average only | beeswarm, strip plot with median line, ridgeline |
| part of a whole (≤5 parts) | pie | single stacked bar with direct labels, or waffle (10×10) |
| flow between stages | table of percentages | funnel as tapered bars with drop-off annotated, or Sankey |
| magnitude across many categories | unsorted bars | sorted horizontal bars, accent on the one that matters |
| two variables per item | table | scatter with labelled outliers and a reference line |
| a "why" behind a number | chart vs peers | driver tree: one number split into its parts, gaps flagged |
| activity by time of day/week | line | calendar or hour × weekday heatmap |
| location | bar by region | map only if geography matters to the story; otherwise sorted bars |

Fit beats novelty. Use an unusual form only when it makes the comparison clearer or more memorable.

For person-level health or education data, one-mark-per-item forms (beeswarm, strip plot) plot aggregated units such as districts or schools, never individuals, and maps go no finer than county or region. Small counts follow the suppression rule in SKILL.md, step 1.

## 2. Annotation

Annotation is the most reliable newsroom move.
- One to three callouts per chart. More becomes noise.
- Each callout is short (2–6 words, plus a number if relevant), set in the label size, and tied to the data by a thin leader line or placed right beside the point.
- Annotate the finding (the peak, the break, the outlier, the launch date), not the obvious.
- A shaded band can mark a period ("Campaign", "Outage") better than a vertical line.
- Keep callouts from covering data: place them in empty space and check in the screenshot.

## 3. Labels, axes and gridlines

- **Direct labels** at line ends or on bars; drop the legend when you can. If a legend is needed, write it into the chart subtitle with coloured words (chart subtitles only; the page headline and chart titles never carry coloured words): "<span style=color:accent>This year</span> vs last year".
- **Gridlines:** horizontal only, 1px, very light (about 8–12% opacity of the text colour), or none plus value labels.
- **Axes:** no vertical axis line; a single baseline. Label a few round ticks (3–5). Put the unit in the chart subtitle, not on every tick.
- **Bars start at zero.** Lines may not, but say so if it matters.
- **Ordering:** sort bars by value unless the order has meaning.
- **Bar geometry:** bar gap about 30–50% of the bar width. Square ends or a small consistent radius (2–4px) only on the value end.
- **Lines:** 1.5–2.5px for context lines, 3px for the hero line, round joins and caps. Add an end dot plus label on the hero line.

## 4. Hero numbers

A hero metric block usually has:
1. a short, muted label in sentence case ("Active learners")
2. the number, clearly larger than its label (about 40–72px), with tabular numerals, in the page's regular typeface
3. a comparison in words and colour ("+18% vs Q2", green only if good)
4. an optional sparkline under it, in the same accent, without axes, ending in a dot

Animate the count-up once on load (under a second), and skip it when `prefers-reduced-motion` is set.

## 5. Library notes

- **Observable Plot** (`@observablehq/plot`, with `d3`): fast to write, easy to restyle. Good default for static and lightly interactive charts. Set `style` and override fonts and colours; use `Plot.text` and `Plot.tip` for direct labels and annotation.
- **D3**: full control for custom forms (bump, beeswarm, driver trees, radial glyphs, draw-on animation).
- **Chart.js / ECharts / Recharts**: acceptable, but restyle everything: fonts, colours, gridlines, tooltips and legends. Their defaults are the template look.
- Load from cdnjs, jsdelivr or unpkg with an exact version (for example `d3@7.9.0`, `@observablehq/plot@0.6.16`), using the UMD or dist file, not a `+esm` or `?module` URL that resolves dependencies at load time.
- Put `integrity="sha384-…"` and `crossorigin="anonymous"` on every external `<script>`. A pinned version doesn't stop an altered file being served; an integrity hash does.
- On pages built over real programme data, even aggregated, vendor the libraries and self-host fonts. Every CDN or font request tells a third party who is viewing the page.
- Charts should resize with their container (ResizeObserver or a viewBox with `width: 100%`).
