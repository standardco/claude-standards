# Counting the app's own records in production

Read this before computing a key figure from the app's own records. The root `CLAUDE.md` forbids production data for development and testing. A year-in-review figure is neither: it's reporting. For analysis, `docs/data-privacy.md` allows aggregated results only, never record-level data. Every rule below exists to keep a query on the aggregate side of that line. A query that returns no rows can still return identifiers, so "no `SELECT *`" is not enough.

## Try an API first

If the project has an API or a read-only MCP server that already exposes the figure (counts by year, by type, by status), use that instead of querying the database. It was built for outside access, its results are already shaped for it, and nothing in this file then applies except the traps at the end. The small-number rule in SKILL.md step 4 still applies to what goes on the page. Check the key's scope before treating a result as a total.

## Querying the database

Aggregate counts are allowed once the person says yes. One yes covers the run. Show each query as you run it, so the person can see what was asked.
- Use a role that can read only the tables you need (or pre-built aggregate views). "Read-only" stops writes, not reads.
- Prefer a replica, with a statement timeout, so a heavy `COUNT(DISTINCT …)` can't slow the primary.
- Inject the credential at runtime with `/1password`, through the client's environment variables (for Postgres, `PGHOST`, `PGUSER`, `PGPASSWORD` and so on). Never use a connection URL, which drivers print in their errors.
- If there's no credential available to you, give the person the queries to run and have them paste back the totals.

## What a query may return

- **Aggregates:** only `COUNT(*)`, `COUNT(DISTINCT col)`, and `SUM` or `AVG` on a numeric column that doesn't identify anyone. Never `MIN` or `MAX` on text, `string_agg`, `array_agg`, `json_agg`, `mode()`, or any other aggregate that returns a stored value.
- **Grouping:** only by low-cardinality dimensions that don't identify anyone: month, event type, status, or region at county level or above. Never group by a person, an account, an ID, a name, an email, an IP address, free text, a request path, or geography below county level. Expect a handful of rows back. If more than about 50 come back, stop: the grouping is wrong.
- **Small numbers:** for any figure about people, apply the threshold (the project's, or 10) to `COUNT(DISTINCT <person key>)`, not to the number of rows. Do this whether the count is grouped (`HAVING COUNT(DISTINCT user_id) >= 10`) or filtered. Don't filter to a single named school, clinic or organisation. Don't run queries whose results could be subtracted to recover a suppressed cell, such as a total alongside every group but one.
- **The project's de-identification rules:** read the de-identification section of the project's `CLAUDE.md`. Never group by, filter on or count distinct values of a column it says to remove.

## Finding the schema

Read table and column names from the code: migrations, models, schema files. If you need more, query only names and types (`information_schema.columns`). Never query `pg_stats` or other statistics views: they hold real column values. Use `SELECT DISTINCT` only on a column the code shows to be a fixed set of values (an enum, a status list), never on free text.

## When something goes wrong

- Don't cast data columns (`(metadata->>'count')::int`). A failed cast prints the value it couldn't convert. Filter first, or use a cast that returns null on failure.
- If an error message shows a data value or a connection string, stop. Tell the person, follow the incident steps in `docs/data-privacy.md`, and don't retry the query.
- Run queries one at a time, so one failure doesn't hide the results after it. If a table is too big to count within the timeout, narrow the date range or leave that figure out. Never narrow it so far that the result falls under the threshold.

## Traps that produce wrong figures

- A "latest upload" timestamp column on a record holds only the most recent upload, so it undercounts. A backfill or reprocessing job re-stamps it, so it can overcount too. Prefer an event or audit table.
- An API key or token can be scoped to part of the data. Check its scope before treating a result as a total.
- A reporting year isn't a submission year. Say "for {year}", not "submitted in {year}", unless the data records when.
