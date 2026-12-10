# Migration flags

## Docusaurus Tabs / TabItem
- **Pages:** Several API and tutorial pages (e.g. `api-reference/sql-api.mdx` originally used `@theme/Tabs`).
- **Action:** Converted to Mintlify `<Tabs>` / `<Tab>` where kept; `tutorials/tutorial-extern.mdx` split into sequential examples to avoid MDX inside list items.
- **Recommend:** Keep Mintlify tabs; review long SQL tab blocks for CodeGroup if tabs are code-only.

## Docusaurus admonitions (`:::info`, etc.)
- **Pages:** Widespread (`ingestion/input-sources.mdx`, API pages, and others).
- **Action:** Mapped to `<Info>`, `<Note>`, `<Warning>`, `<Check>`, `<Danger>`.
- **Recommend:** Accept; `title` on `<Info>` in theme v2 is ignored—titles merged into body where needed.

## Docusaurus `BrowserOnly` redirect
- **Pages:** `tutorials/tutorial-jdbc.mdx`
- **Action:** Replaced with internal link to `/querying/sql-jdbc`.
- **Recommend:** Accept for preview; source used client-side redirect to JDBC docs.

## Apache license HTML comments
- **Pages:** Most converted pages.
- **Action:** Stripped ASF license blocks; remaining instructional HTML comments converted to `{/* */}`.
- **Recommend:** Accept.

## OpenAPI from endpoint docs
- **Pages:** `openapi/druid-api.json` (built from `api-reference/*.mdx` HTTP method lines).
- **Action:** Generated OpenAPI 3 with playground; prose remains on legacy API overview pages; ~100 paths from documented `METHOD /path` lines (duplicate paths deduped by last write in builder).
- **Recommend:** Customer may replace with a canonical spec if Apache publishes one; overlay per-endpoint descriptions from MDX as needed.

## Marketing / comparison pages
- **Pages:** `comparisons/*` (six pages)
- **Action:** Excluded—not in Druid docs sidebar or cross-links.
- **Recommend:** Exclude unless marketing wants them in footer.