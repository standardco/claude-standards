---
name: signature-dataviz
description: Art direction for data visualizations and dashboards that should look designed rather than like Excel output or a stock admin template — finding the story, committing to a visual direction, palette and number typography, chart forms and annotation, composition, motion, and a screenshot critique loop
when_to_use: Opt-in. Run only when the user invokes /signature-dataviz, for a report, data story, shareable chart or standalone dashboard that should stand out. A plain "make a dashboard" does not invoke it. Use alongside a dataviz skill (chart correctness and accessibility) if one is installed.
argument-hint: "[what to build, e.g. a data story from coverage.csv]"
disable-model-invocation: true
allowed-tools: Read Glob Grep
---

# Signature Dataviz

Data visualizations with a wow factor: pages someone would screenshot and share, not something Excel or a dashboard template could make. This skill is the art-direction layer. Correctness still matters (honest axes, readable labels, accessible contrast), and if a `dataviz` skill is installed (Anthropic ships one), load it too for chart mechanics. This skill decides what the page *says* and how it *looks*.

Written by Alex Pavluck ([@alexpavluck](https://github.com/alexpavluck)).

## Where it applies

- **Standalone pages** — a report, data story, shareable chart, artifact, or a dashboard with no design system of its own — get the full workflow, including choosing a visual direction.
- **Inside an existing app**, the project's design system, component library or `DESIGN.md` wins, as the base Design baseline requires. Don't restyle the surrounding app.
  - **Keep:** the story and titles (step 1), chart forms (step 4), labelling (step 5), chart craft (step 6), hover and tooltip behaviour (step 8), and the screenshot critique (step 9).
  - **Skip:** choosing a direction and palette (steps 2 and 3), the typeface choice in step 5, and step 8's entrance motion and control styling. Use the project's colours, fonts, components, motion conventions and charting library instead.
  - **Limit** step 7 to the hierarchy within the area you're adding; don't re-lay-out the page around it.
- **On standalone pages**, this skill's single entrance motion (step 8) and the accent glow in the Luminous dark direction are deliberate exceptions to the base Design baseline's motion and blur rules. Use them only here, and only as described.

## Inputs

Check the project's `CLAUDE.md` → `## Skill Configuration` → `### signature-dataviz` first:
- Brand palette and typefaces, or a design system to follow
- Default visual direction, if the project has settled one
- Small-number suppression threshold (see step 1)

Then read `references/taste.md`, the team's default taste. Precedence: what the user says in this conversation, then the project's design system (inside an app) and configuration, then `taste.md`, then the general guidance here. The small-number rule in step 1 is a privacy rule, not taste, and none of these override it.

## Why default dashboards look like Excel

It's rarely one thing. It's a pile of defaults, each harmless alone:
- a row of four equal KPI cards, then two equal charts, then a table
- a legend box instead of labels on the lines
- every series in a different saturated colour, so nothing stands out
- titles that name the topic ("Revenue") instead of saying what happened
- the system font, with numbers set at the same size as their labels
- gridlines, borders, drop shadows and rounded cards everywhere, all at equal weight
- no annotation: the reader has to find the story themselves

The fixes below each remove one of these defaults with a deliberate choice. A page reads as designed when nearly every element is a choice, not a default.

## Steps

### 1. Find the story before drawing anything

Look at the data and write the headline as a sentence that states the finding, with the number: "Completions doubled after the March redesign, but module 4 still loses a third of learners" This is the single biggest difference between a designed page and a template. A template shows data; a designed page makes a point.

- Write one headline for the page, and one short "so what" title for each chart ("Signups peak on Mondays", not "Signups by weekday"). Keep every title accurate to the data: no exaggeration, and state the unit and period (in the title or the line beneath it).
- Pick the **hero**: the one number or chart that carries the headline. It gets the most space, the biggest type and the accent colour. Everything else supports it.
- Decide what the reader should compare. That decides the chart form (step 4).

If the data doesn't support a clear story, say what the page lets people explore instead, and still pick a hero.

**Small numbers.** Much of our data is public health and education data. A small count of people, or of cases, visits or other events about people — a district with 3 cases, a school with 2 learners in a group — can identify people even when the dataset is de-identified. Use the project's small-number threshold (`### signature-dataviz` configuration) if it has one, otherwise 10. Counts under it must not appear anywhere in the output: not in labels, annotations or the hero, and not in tooltips, tables, alt text, the data embedded in the page source, or rates and percentages built on them ("100% of group X" when group X is 3 people). Aggregate or suppress before the data goes into the page. Where a total is shown, suppress a second cell too, so the hidden one can't be worked out by subtraction. Say in the caption that small counts are suppressed. Don't offer pick-your-own-group interactions that reach suppressed groups.

**Person-level data.** Forms that draw one mark per item — beeswarm, strip plot, data-art glyphs — are for aggregated units (districts, schools, countries), never individual learners or patients. Maps of person-level data go no finer than county or region. The data reaching Claude must already be de-identified and aggregated under the base rules; this skill doesn't change that.

### 2. Commit to one visual direction

Pick one direction from `references/directions.md` that fits the subject and audience, and commit to it across the whole page: palette, type, background, chart styling and motion. If the user named a style or gave references, or the project configuration sets a direction, match that instead.

State the direction in one line before building, for example: "Editorial: warm off-white paper, serif headline, ink-black charts, one vermilion accent on the finding." A page with a clear point of view beats a page that's safe everywhere.

Don't default to "dark mode SaaS with a blue-purple gradient". It's the dashboard equivalent of Times New Roman.

### 3. Colour: one loud thing

Choose the palette from the subject, the brand (if there is one) and the direction. The palettes in `references/taste.md` show the kind of palette the team likes; they're options, not defaults. Don't reuse the same one on every page, or everything starts to look alike.

Use the 60-30-10 rule: about 60% background/main colour, 30% a supporting tone, 10% or less a loud accent. In dataviz the accent has a job: it marks the thing the headline is about (the series, bar, point, or the hero figure — never words inside a title). Everything else is muted, using greys or tints of the main hue, so the accent has something to stand out from.

- Colour encodes meaning, not decoration. If two things are the same colour, the reader assumes they're related.
- One highlighted series plus grey context beats six rainbow series almost every time.
- Use semantic colours (bad/good) only where something is actually bad or good, and only one or two of them.
- Check contrast: text needs 4.5:1 (3:1 for large text); chart marks against the background need about 3:1 (this applies inside an app too; see step 6). Bright accents (lime, coral, cobalt, orange) often fail for small text, so use them for marks and fills and put text in a darker shade. `references/taste.md` lists checked palettes.

### 4. Choose chart forms on purpose

Pick the form from the comparison the reader needs, then check whether a less obvious form says it better. Reaching past bar/line/pie is one of the quickest ways to look un-Excel-like, but only when the form genuinely fits. `references/chart-craft.md` has a menu of forms and when to use each one.

Quick defaults to beat:
- many categories over time → small multiples or a highlighted line with grey context, not a spaghetti chart
- before/after across groups → slope chart or dumbbell
- ranking change → bump chart
- distribution → beeswarm, strip or ridgeline, not an average alone
- part-of-whole with few parts → a single stacked bar or waffle, not a pie
- one big number → a hero numeral with a sparkline and a comparison, not a gauge

### 5. Titles, labels and typography (Tufte)

This skill follows Edward Tufte's approach: thorough, direct labelling so nothing is ambiguous, with as little non-data ink as possible. The graphic should explain itself.

- **Thorough, direct labelling.** Write explanations, data values and key events directly on the graphic, so the reader never has to work out missing context.
- **Descriptive titles and units.** Every chart gets a clear, accurate title that reflects the data. State units on axes and scales; for money over time, say whether it's nominal or inflation-adjusted.
- **Direct labels, not legends.** Put labels next to the lines, bars or points they name, so the reader doesn't scan back and forth to a key.
- **Subdued typography.** Keep text clean and understated. No decorative or display fonts, no italic or differently coloured words in titles, no heavy borders or boxes around text, and bold only for a few key values. Text supports the data; it doesn't compete with it.
- **No eyebrow labels.** Don't put a small kicker line (like "HEALTH SPENDING, 2022" in capitals with a rule) above the headline. Put the subject, period and source in the title, the line beneath it or the caption.
- **Text and graphic work together.** The headline, the short introduction, the chart titles and the caption explain one another without repeating each other.

Typography details:
- Use one or two clean, highly readable typefaces (for example Inter, IBM Plex Sans, Source Sans 3, Source Serif 4). A headline can be larger and semibold, but set in the same restrained style as the rest of the page.
- Use `font-variant-numeric: tabular-nums` wherever numbers line up or animate.
- Numbers can still lead: a key figure can be larger than its label, with the unit and label beside it in a muted colour. Keep it in the page's regular typeface, not a decorative one.
- Give every number context: the comparison ("+18% vs last quarter"), a target or a benchmark. A number with no comparison is trivia.
- Format for humans: 12.4k, $1.2m, 38%. Not 12,431.000.
- Use sentence case and no full stops in headings.

### 6. Craft the chart itself

This is where pages go from good to striking. Details in `references/chart-craft.md`. The essentials:
- **Label directly.** Put series names at the end of lines and values on bars. Drop the legend whenever you can.
- **Annotate the story.** Add one or two short callouts on the chart itself ("Redesign launched", "Peak: 4,210") with a thin leader line. This is what newsroom charts do and dashboards don't.
- **Quiet the frame.** Use few, light gridlines (or none), no chart borders, no 3D, and axis labels in the muted colour. Thin baseline only.
- **Sort.** Sort bars by value unless the order has meaning (time, scale).
- **Use real geometry.** Consistent mark widths, thoughtful corner radius (or none, deliberately), generous spacing between bars.

Chart marks need about 3:1 contrast against the background, whoever's palette you're using.

On standalone pages, use D3 or Observable Plot for custom forms and full control; inside an app, use the project's charting library. If you use Chart.js, ECharts or Recharts, restyle everything; their defaults are exactly the "template" look. Pin exact library versions, load them with Subresource Integrity, and on pages over real programme data vendor them instead (see `references/chart-craft.md`).

### 7. Compose the page like an editor

- **Hierarchy first.** The hero takes the largest area: a big headline number with its chart, or one full-width chart. Supporting views are visibly smaller.
- **Asymmetry over equal grids.** A bento layout with one large tile and several smaller, varied tiles (a number, a sparkline, a small chart, a note) reads as designed. Four identical cards in a row reads as a template.
- **Text is part of the design.** Use a headline and a one-line deck under it, chart titles that state findings, and a short source/notes line. Pages that read like a story feel premium.
- **White space is a feature.** Fewer, bigger things. If something doesn't support the headline, cut it or move it below the fold.
- Make it work at phone width: stack the tiles and keep the hero first.

### 8. Motion and interaction (restrained)

- On standalone pages only, one entrance moment: lines draw in, bars grow, or the hero number counts up. Do it once, quickly (600–1000ms, eased), and respect `prefers-reduced-motion`.
- Hover: a crosshair or highlight plus a clean tooltip with the formatted value and its comparison. Dim the other series on hover.
- Controls (filters, toggles) should look like part of the design, styled in the page's own language, not browser defaults.
- For a data story or a chart meant to be shared, consider one interaction idea that makes the reader think, if it fits the story: guess before the answer is revealed, pick your own country or group to compare, or scroll through the story step by step. One good idea beats many controls. Skip this for operational dashboards.

### 9. Critique it from a screenshot, then fix

Render the page and look at it as an image. If you can, take a real screenshot (headless Chrome, Playwright or browser tools). Then check:
- **Squint test:** blur your eyes. Is the hero the first thing you see? Is there exactly one loud colour?
- **Excel test:** Could a default chart tool have made this? If yes, which defaults are left? Remove them.
- **Story test:** Read only the headline and chart titles. Do they tell the story?
- **Overlap and overflow:** labels colliding, text cut off, annotations covering data, tooltips off-screen.
- **Contrast:** small text on bright accents; muted labels too faint.
- **Phone width:** nothing overflows sideways.

Fix what you find, then check again. Usually one or two rounds is enough.

## Things that make data pages look cheap

Avoid these unless the user asks for them:
- gradients on bars, 3D charts, pie charts with more than three or four slices, donut charts used as decoration
- gauges and speedometers
- rainbow palettes and the library's default colour cycle
- drop shadows on every card, plus a border, plus a rounded corner
- tiny KPI deltas in green/red with arrows as the only story
- emoji as icons
- eyebrow/kicker labels above the headline, italic or two-colour words in titles, and decorative display fonts
- boxes, heavy borders and excessive bold or colour around text
- placeholder-looking data (perfectly round numbers, identical trends) when you're making sample data; make sample data plausible and a little messy

## When the user shares references

If the user shows examples they like (screenshots, links, saved posts), extract the specific choices (palette with hex codes, type style, chart forms, annotation style, layout) and apply them to this page. Their stated taste outranks everything else here.

Don't edit `references/taste.md` from a session. The installed skill is a copy, so an edit there stays on one machine and drifts from the repo. If the preference should last, offer to add it to the project's `### signature-dataviz` configuration, or, for the whole team, to propose a change to `taste.md` in claude-standards by PR.
