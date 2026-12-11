# {{PRODUCT}} {{YEAR}} year in review

The {{PRODUCT}} {{YEAR}} newsletter as a single static web page, ready to add to {{PRODUCT_DOMAIN}}.

**Audience:** {{AUDIENCE: internal (who) or public}}. {{INTERNAL_NOTE: for an internal page, "Screenshots and names were checked for this audience only. Before publishing it anywhere wider, replace any production screenshots with demo ones and check every name again." Delete for a public page.}}

## Files

- `index.html`: the whole page. All CSS is in one inline `<style>` block, and one short inline `<script>` labels table cells for the phone layout. There is no framework or build step. Under a strict Content Security Policy, allow those two blocks by hash or move them into files; don't add `'unsafe-inline'` to the whole site for them.
- `img/`: screenshots (JPEG) and the {{PRODUCT}} and Standard Co logos (SVG), referenced by relative path.

## Adding it to the production site

1. Copy `index.html` and the `img/` folder to a route such as `/{{YEAR}}` or `/news/{{YEAR}}-year-in-review`. Keep `img/` next to the page, or update the `img/...` paths.
2. The page loads its fonts ({{FONTS}}) from Google Fonts, which sends each visitor's IP address to Google. For the production site, self-host them: download the files, serve them from the site, and replace the Google Fonts `<link>` tags with `@font-face` rules. If you keep Google Fonts, the Content Security Policy must allow `fonts.googleapis.com` and `fonts.gstatic.com`.
3. The page is self-contained, so it can sit outside the app layout. To embed it inside the app shell instead, move the `<style>` block into the page's stylesheet. The class names are short and generic (`.wrap`, `.story`, `.big`, `.more`), so scope them under a wrapper class to avoid clashes.

## Notes

- Responsive, checked at 1280px (desktop) and 500px wide, plus phone width in a browser's responsive mode, with a light and dark theme (`prefers-color-scheme`).
- Print styles are included (`@media print`), so printing from a browser gives a clean multi-page layout.
- Screenshots were cropped or redacted to remove account details. {{SAMPLE_DATA_NOTES: say which screenshots use sample data, or delete this placeholder}}
