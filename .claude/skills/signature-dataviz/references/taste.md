# Taste

The team's default taste for this skill, first tuned by Alex Pavluck. It outranks the general guidance in SKILL.md. A project's `### signature-dataviz` configuration outranks it, and what the user says in the conversation outranks both.

Don't edit this file from a session; the installed copy drifts from the repo. Propose changes to claude-standards by PR.

## What we're after

- Data visualizations and dashboards with a wow factor: not just something Excel could make.
- Distinctive rather than template-looking. Generic consulting-style templates are the thing to move away from.
- Mostly web pages and HTML dashboards.
- Titles and labels follow Edward Tufte: thorough direct labelling, descriptive and accurate titles with units, direct labels instead of legends, subdued typography with no chartjunk, and text and graphics that explain each other (details in SKILL.md, step 5).
- Headlines carry no eyebrow or kicker label above them, and no italic or differently coloured words. An early test round showed pages built with this skill were clearly better than without it, but these two headline habits were the part people disliked.

## Ideas from references

- Insight-first titles: a title states the finding with its number ("EBIT is $6m ahead of budget"), not the topic ("Financials"). Read only the titles and they should tell the story.
- Driver tree: split one number into its parts, put the comparison value in every box, flag gaps in red, and follow the red path to the finding.
- Accent on one meaningful detail: in a chart it's the series or number the headline is about.
- Bento-grid layout with one large hero card and smaller, varied cards (a big number with a sparkline, a stat, a small chart, a note).

## Inspiration sources

Real product dashboards (Mobbin; Stripe, Linear, Vercel Analytics), expressive dataviz (Information is Beautiful Awards, The Pudding, Federica Fragapane, Giorgia Lupi, Shirley Wu, Nightingale), newsrooms (FT, NYT Upshot, Bloomberg, Reuters, Our World in Data), galleries (Tableau Public Viz of the Day and Iron Viz, Observable, D3 gallery). Dribbble/Behance are for mood only.
