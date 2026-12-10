# Design notes: Apache Druid

Extracted on 2026-12-09 from the rendered sites with headless Chrome (computed styles and stylesheet rules), and from the public website source repo. Every value below names where it came from.

## Sources

| What | URL |
| --- | --- |
| Marketing site (canonical) | https://druid.apache.org/ |
| Docs site | https://druid.apache.org/docs/latest/design/ |
| Website source (Docusaurus 3.7.0) | https://github.com/apache/druid-website-src |
| Docs source (Markdown + `website/sidebars.json`) | https://github.com/apache/druid/tree/master/docs |
| Official logos (ASF logo archive) | https://www.apache.org/logos/res/druid/ |
| Requester's design reference | https://developer.apple.com/design/human-interface-guidelines/design-principles |

No published design system, brand guideline page, Storybook or Figma community file exists for Druid. The ASF logo archive is the only official brand asset source. Druid is an Apache project, so the brand is governed by the ASF trademark policy (footer text on every druid.apache.org page).

## Platform

- Both the marketing site and the docs run on Docusaurus v3.7.0 (`<meta name="generator" content="Docusaurus v3.7.0">` on https://druid.apache.org/).
- Light mode only. Rendering with `prefers-color-scheme: dark` still returns `data-theme="light"`; there is no theme toggle.
- One sidebar, no tabs: 12 top-level entries (`website/sidebars.json`): Introduction to Apache Druid, Getting started, Design, Ingestion, Data management, Querying, API reference, Configuration, Operations, Development, Release info, Papers.
- No "Edit this page" link and no last-updated timestamps on docs pages.

## Colors

| Token | Value | Where it came from |
| --- | --- | --- |
| Body text (ink) | `#1C1C26` | computed `body` color on both sites; `src/css/index.css` `.druid-masthead .button { color: #1C1C26 }` |
| Navbar background | `#242526` | computed `.navbar` background (`navbar--dark`) on both sites |
| Navbar links | `#9CAEFF`, weight 500, white on hover | computed `.navbar__link`; `src/css/index.css` `.navbar__link` |
| Hero (masthead) background | `#3B3B50` | `src/css/index.css` `.druid-masthead` |
| Hero buttons | `#9CAEFF` background, `#1C1C26` text, 2px radius, weight 600, white on hover | `src/css/index.css` `.druid-masthead .button` |
| Link / call-to-action blue | `#4460DE` | computed `article p a` on the docs; `src/css/index.css` `.button { background-color: #4460de }` |
| Docusaurus primary (sidebar active) | `#008ADC` | `src/css/customTheme.css` `--ifm-color-primary` |
| Feature icon circles | `#CBD5FF`, `#A7F1D9`, `#FFD8A8` (repeating) | `src/css/base.css` `.features .feature:nth-child(3n-2/3n-1/3n) .fa` |
| Footer background | `#F5F6F7` | computed `footer` background |
| Footer copyright text | `#AAAAAA`, 14px | `src/css/index.css` `.footer__copyright` |
| Logo mark cyan | `#29F1FB` | fill in the ASF `druid-1.pdf` / `druid-2.pdf` vector logos |
| Table and card borders | `#DADDE1` | computed `article table th` and `.pagination-nav__link` border |

Contrast checks (WCAG ratio): `#4460DE` on white 5.28; `#9CAEFF` on `#1C1C26` 7.97; `#9CAEFF` on `#242526` 7.25; white on `#3B3B50` 10.9; `#1C1C26` on white 16.89. `#008ADC` on white is only 3.7, so the preview uses `#4460DE` as the primary.

Dark mode (the source has none; derived, same hue family 229°): page `#1C1C26` (the brand ink), navbar `#242526` (unchanged), accent `#9CAEFF` (the navbar link color), text `#E6E6EF`.

Mintlify mapping: `colors.primary #4460DE`, `colors.light #9CAEFF`, `colors.dark #2240C3` (HSL 229°, 70%, 45%).

## Typography

- Family: `'Open Sans', Arial, Helvetica, sans-serif` (`src/css/base.css` line 42). The site does not load Open Sans as a web font (only Font Awesome loads), so visitors without it see Arial. Open Sans is on Google Fonts, so the preview loads it properly.
- Weights: body 400, headings 600, buttons 600, navbar links 500.
- Sizes on the docs: H1 43.2px (2.7em), H2 35.2px (2.2em), H3 27.2px (1.7em), H4 1.4em; hero lead 1.7em / 600.
- Code: `SFMono-Regular, Menlo, Monaco, Consolas, Liberation Mono, Courier New, monospace` at 85%, inline background `rgba(27,31,35,.05)`, 3px radius (`src/css/index.css`).

## Shape and density

- Buttons: 2px radius, 9px 12px padding, no border (`.druid-masthead .button`).
- Feature cards: white, `box-shadow: 0 2px 8px rgba(0,0,0,.1)`, 5px radius, 20px padding, three columns, 20px gap (`.druid-feature`, `.druid-feature-container`).
- Feature icons: 54px circles in the three pastels above, Font Awesome glyph centered (`.features .feature .fa`).
- Shadows over borders on cards; 1px `#DADDE1` borders on tables and pagination.
- Docs radius: `--ifm-global-radius: 0.4rem`; sidebar active item 4px.

## Logo and favicon

- Official vector lockups: https://www.apache.org/logos/res/druid/druid-1.pdf (cyan mark, black wordmark, for light backgrounds) and `druid-2.pdf` (cyan mark, white wordmark, for dark backgrounds). Converted to SVG with PyMuPDF, every path given an explicit fill: `logo/druid-light.svg` (wordmark `#000000`) and `logo/druid-dark.svg` (wordmark `#FFFFFF`).
- The navbar on druid.apache.org uses `static/img/druid_nav.png` (white wordmark) on the `#242526` bar.
- Favicon: `static/img/favicon.png` (32×32) from druid-website-src, already committed by the migration as `/favicon.png`.

## Chrome

- Navbar, left to right (https://druid.apache.org/): logo, Technology (`/technology`), Use Cases (`/use-cases`), Powered By (`/druid-powered`), Docs (`/docs/latest/design/`), Community (`/community/`), Apache® dropdown (Foundation, Events, License, Thanks, Security, Sponsorship), Download (`/downloads/`), search. No product or section dropdown; the Apache® menu is ASF links.
- Footer: `#F5F6F7`, a small cyan mark, then "Copyright © 2026 Apache Software Foundation. Except where otherwise noted, licensed under CC BY-SA 4.0. Apache Druid, Druid, and the Druid logo are either registered trademarks or trademarks of The Apache Software Foundation in the United States and other countries."
- Social and community links (https://druid.apache.org/community/): GitHub `apache/druid`, Slack (`/community/join-slack`), X/Twitter `@druidio`, LinkedIn group 8791983, Meetup topic `apache-druid`, dev mailing list, user Google group.

## Imagery

- Hero watermark: `static/img/watermark-dark.png` (1360×930), the speed-line "D" drawn in dark strokes over `#3B3B50`, `background-size: 800px`, positioned `26% -76px`. A light variant `watermark-light.png` (960×930) exists.
- The speed-line "D" (horizontal motion strokes curving into a D) is the one recognizable visual element. It becomes the signature motif.
- Architecture diagram `docs/assets/druid-architecture.svg` (already in `images/druid-assets/`).
- No product illustrations, customer logos or photography on the home page. The Powered By page lists companies, but none appear on the home page, so the preview shows none.

## Home page content (https://druid.apache.org/, `src/pages/index.js`)

- H1 "Apache® Druid"; lead "A high performance, real-time analytics database that delivers sub-second queries on streaming and batch data at scale and under load."
- Buttons: Download, Join Slack, GitHub.
- Overview: Sub-second queries at any scale; High concurrency at the lowest cost; Real-time and historical insights (copy in `src/pages/index.js`).
- Key Druid Features: nine cards (`static/js/FeatureList.js`).
- Recent Releases widget (`static/js/version.js`): 39.0.0 Nov 19 2026, 38.0.0 Oct 1 2026, 37.0.0 May 8 2026.

## Apple design principles (requester's reference)

Eight principles, page updated June 8, 2026: Purpose (make something meaningful), Agency (let people do things their own way), Responsibility (act in people's best interest), Familiarity (build on what people know), Flexibility (adapt to diverse contexts and needs), Simplicity (be clear and direct), Craft (care about every detail), Delight (make it human). Layout traits of the page itself: a very large title, a large lead sentence, generous whitespace, and a two-column grid where each item is an icon, a title, a bold one-line summary, then a paragraph.
