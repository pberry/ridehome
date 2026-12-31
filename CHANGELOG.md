# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

### Added
- **Festive Wrapped styling** 🎄 - Year-end Wrapped pages get holiday cheer via CSS
  - Twinkling string of lights, gentle CSS snowfall, candy-cane `h2` underlines, garland section dividers with 🎁/⛄/🔔 ornaments, present-wrapped tables with gold podium ribbons, and a holiday greeting card
  - Markup hooks live in `docs/_includes/wrapped-header.md`, so every year's report (2018–2026) picks it up without regeneration
  - Styles in `docs/assets/main.scss` are scoped with `.post-content:has(.festive-wrapped)`; the rest of the site is untouched
  - Light/dark theme aware with WCAG AA text colors; respects `prefers-reduced-motion` (lights stop twinkling, snow stops) and hides decorations when printing

- **`GLOSSARY.md`** - Defines Link, Category, Uncategorized, Other Tech News, Source, Wrapped and Company Mention

- **`extract.py --dry-run`** lists what would be added or corrected without saving, and **`--date`** processes episodes from specific days, however old

### Changed
- **Reading notes has one home** - New `episode_notes.py` turns an episode's notes into links, replacing `html_parser.py` and half of `episode_ingest.py`
  - Tests put notes in and check the links that come out. Nine of the old ones tested patterns the daily run no longer used
- **Reading the archive has one home** - New `archive.py` reads every link once, and all pages and Wrapped reports work from that instead of ten queries of their own. No page changed
  - "Today" is the Pacific date everywhere, and tied sources are in name order
  - Page tests use made-up links instead of hand-written copies of the database table
- **Source identity has one home** - New `sources.py` settles the source of every link, replacing `source_normalizer.py` and `migrate_sources.py`
  - Capitals, spaces, punctuation and a leading "The" no longer matter, so "9to5 Mac" and "9to5Mac" are one source
  - Different names for one outlet are merged: Twitter and X are "Twitter/X", Associated Press is "AP", BBC News is "BBC", NYMag is "New York Magazine"
  - Every daily run applies the lists to all stored links, so a new spelling is one edit
  - 888 links were updated, leaving 980 different sources instead of 1,072. All Wrapped reports were rewritten with the new names
- **Wrapped counts from the database** - `year_wrapped.py` no longer reads its numbers back out of the year pages. All reports from 2018 to 2026 were rewritten
  - Claude Sonnet 5.6 writes the closing paragraph from the year's titles (new `claude_summarizer.py`), replacing the fixed sentences in the script
  - The bottom line says which episodes are covered instead of when the page was generated
  - The command takes several years at once. `--year`, the printed report and `rebuild_all.py --wrapped` are gone
- **Source Trends chart is interactive** - Click a source to highlight its line, click again or press Escape to clear; hover over, tap or arrow-key to a dot to see its month and count
  - `source_race_plot.py` now writes a table of the counts to `docs/_includes/source-race.html`, and `docs/assets/js/source-race.js` draws the chart from it. The table stays available under the chart, and is what shows without JavaScript
  - Follows the dark theme, fits phones, and uses a colorblind-checked color order
  - Totals beside the sources cover exactly the months shown
  - Removed `docs/assets/source-race.svg` and the matplotlib dependency
- **Site build has one outcome** - `build_site()` in `rebuild_all.py` builds every page and returns what was written, unchanged or failed
  - Every daily run builds the site, so a page that failed is repaired by the next run
  - A page that fails keeps its previous version, the others are written, and the run fails naming it. The workflow still commits new links
  - `rebuild_all.py --force` is now `--wrapped`, since unchanged files are skipped anyway
  - The race chart is rebuilt on every build and is identical for the same data, instead of changing about 1,100 lines a day
- **Categorization has one home** - New `link_categorizer.py` finds uncategorized links, retries, saves and reports; `claude_categorizer.py` now only makes the Claude call
  - `extract.py` categorizes once after storing both link types, then rebuilds the site once if links were added or categorized
  - Links still uncategorized after a run appear as a GitHub Actions warning; the run stays green so new links are still committed
- **Category identity has one home** - `categories.py` owns the category names, slugs and page addresses, replacing four copies of the slug function and a hand-kept label map
  - The homepage lists the categories that have links in the database, as the sidebar does
  - "Top Topics" counts only categorized links; the keyword guess for uncategorized ones is gone
- **Episode ingest has one home** - New `episode_ingest.py` stores links from the last 14 days of episodes, matched by feed id (new `episode_guid` column, added automatically)
  - Links the host adds later are picked up, and corrected titles or addresses are updated. Nothing is deleted
  - `extract.py` always handles show links and longreads together and no longer asks for confirmation
  - A GitHub Actions warning appears when recent notes mention links or longreads but none could be read

### Fixed
- **Longreads added later stayed show links** - When the host put a longreads header above links already stored as show links, the link type was not corrected. Ingest now corrects it. A stored longread stays one when the notes stop yielding it, as on 2020-04-17
- **Sources written onto pages unescaped** - Current Status, Source Trends and the Wrapped reports now escape sources through `page_text.py`, as the other pages do. A source containing `{%` could have stopped the site build. No page changed
- **Sponsors stored as show links** - A sponsor list was taken for the show links when it was the only list, or the first of two headed "Links:". 41 such links from 2020 to 2024 were removed
- **Show links lost** - 19 links were added to four episodes: 2021-04-15, 2021-09-30, 2022-01-15 and 2022-06-06, which had both "WWDC Links:" and "Non-WWDC Links:". The Wrapped reports for 2020, 2021, 2022 and 2024 were rewritten
- **Episode titles cut at " - "** - Only a date at the start is dropped now. "Presidential Alert - No Action Is Needed" (2018-10-03) and '"Peace. Out." - Travis Kalanick' (2019-12-26) are whole again
- **Titles with special characters** - Seven links showed up as raw `[title](address)` text, on the year and category pages. New `page_text.py` writes every link onto the pages and escapes what Markdown, HTML or Jekyll would act on
  - A title with `|` became a table, and `*`, `_` or `<` could vanish or change the text. A title containing `{%` would have stopped the site from building
  - 50 stored titles still had Markdown in them from the old import (`**Miro.com**`), and 4 addresses were cut off at a parenthesis. They are now plain text and complete
- **Source Trends counted days it didn't show** - Up to a month before the first month shown could affect which sources appeared
- **Source names were cut short** - A single hyphen or slash was taken for "Author/Publication", so "Ming-Chi Kuo" became "Ming" and "24/7WallStreet" became "24". The original names were restored from the feed and git history
- **Links without a source** - 176 links had none although the notes name one
- **Sources corrected by the host after release** were not picked up
- **Wrapped counted Friday episodes twice** - An episode with both show links and longreads now counts once, so the 2025 total goes from 292 to 243
- **Wrapped company mentions were about twice too high** - Addresses, sources and episode titles counted too. A mention is now a link whose title names the company, so OpenAI in 2025 goes from 391 to 198
- **Failed site builds passed quietly** - The run stayed green and the pages stayed old until a link changed
- **The New York Times appeared twice in the race chart** - "The New York Times" is now stored as "NYTimes". Likewise "The Washington Post" is stored as "Washington Post" and "Venture Beat" as "VentureBeat". The 112 links already stored under the old names were updated
- **Category names on the homepage** - "Fintech" and "Ipo" now read "FinTech" and "IPO"
- **Miscategorized link** - T-Mobile live translation (2026-02-11) moved from Automotive/Mobility to Other Tech News
- **Second episode on a day was skipped** - Only episodes dated after the newest stored link were considered, which lost the evening episode of November 10, 2026. Year pages and the homepage also merged same-day episodes; they now keep them apart
- **Show links read as longreads** - On January 30, 2026 the header said "Weekend Longread:" and the intro matched instead, losing the real longread
- **Corrupted feed download crashed the run** - Downloads are retried; a feed that stays unreadable or empty now fails the run instead of passing quietly
- **Links left without a category for good** - The daily run only looked at links it had just added, so a failure was never retried. It now covers every uncategorized link (29 at the time of the fix)
- **Titles containing U+2060 never matched** - Answers are now matched by number instead of by the title Claude repeated back
- **One bad answer discarded a whole batch** - Valid answers are saved and only the rest are asked again
- **Backfill filed unmatched titles under "Other Tech News"** - They now stay uncategorized. Links already mislabelled this way are not changed
- **Sidebar link test** - `test_link_paths.py` looked for sidebar HTML in the generated markdown, which only has a Jekyll include. It now checks the include and the sidebar file (thanks @rlorenzo, #29)
- **README** - Setup, rebuild and test commands match the current scripts and `uv`; references to deleted files are gone (thanks @rlorenzo, #29)

### Removed
- **`backfill_ai_categories.py`** - The daily run already categorizes every uncategorized link. The schema tests from `test_backfill.py` are now in `test_db_schema.py`
- The `source_race_plot.py` command; the site build writes the chart data
- The `link_checks` table: 27,671 results of a single broken-link check on December 21, 2025, which nothing read. It was more than half of `ridehome.db`. The results are still in older versions of the file in git
- The one-time import from the old markdown pages: `load_db.py`, `markdown_parser.py`, `db_writer.py` and `add_episode_title_column.py`. To recover the database, use an earlier version of `ridehome.db` from git, which also keeps the categories and episode titles that an import would lose
- The separate commands of the year, category, homepage and status generators, `source_race_plot.py --force`, and the `.source_race_last_run` marker file
- `extract.py` options `--type`, `--print`, `--skip-db` and `--yes`, the unused `showlinks.py`, and the `html2text` dependency
- `test_normalize.py` and `test_categorizer_retry.py` (no assertions; the second called the live API), the categorizer demo and `invalid_categories.log`

## [2.2.0] - 2026-06-28

### Added
- **Source race plot** (`source_race_plot.py`) - Horse race SVG chart showing monthly link counts for the top 10 sources over the last 24 months
  - Outputs `docs/assets/source-race.svg` — scales to any resolution, text is selectable, 75% smaller than equivalent PNG
  - Uses `svg.fonttype = 'none'` so the SVG references browser fonts rather than embedding glyph paths
  - Idempotent: only regenerates on the first run of a new calendar month (state tracked in `.source_race_last_run`)
  - `--force` flag to regenerate on demand; `--top N` and `--lookback` to adjust scope
  - Right-edge labels anchored to the last complete month to avoid partial-month label pileup
  - Integrated into `rebuild_all.py` (runs after category pages, before index)
  - Added `matplotlib>=3.10.0` dependency

## [2.1.1] - 2026-05-28

### Fixed
- **Longreads stopped updating May 1, 2026** - Host shortened section header from "Weekend Longreads Suggestions" to just "Longreads"; the old pattern `"Weekend Longreads|Longreads Suggestions"` no longer matched
  - Updated pattern in `extract.py` to `"Weekend Longreads|^Longreads|Longreads Suggestions"` — the `^Longreads` anchor matches standalone headers without matching timestamps like "15:35 Longreads"
  - April 17, 2026 longreads are also missing from the DB (same cause, same intermittent header change)
  - Added two new test cases in `test_html_parser.py`: standalone "Longreads" header detection and timestamp exclusion with the broader pattern

## [2.1.0] - 2026-01-21

### Changed
- **Upgraded Claude API model** - Migrated from Haiku 3.5 to Haiku 4.5
  - **Reason:** Claude 3.5 Haiku (claude-3-5-haiku-20241022) is being deprecated
  - **New model:** claude-haiku-4-5-20251001 (Haiku 4.5)
  - **Benefits:**
    - Improved intelligence and categorization quality
    - Better availability and performance
    - Same pricing ($1/$5 per MTok)
  - **Files updated:**
    - `claude_categorizer.py` - Default model parameter in categorization functions
    - `backfill_ai_categories.py` - MODELS dict updated for both haiku and sonnet
    - `extract.py` - Model reference in RSS extraction
    - `test_backfill.py` - Test assertions
    - `test_categorizer_retry.py` - Test model parameter
  - Affects: All AI categorization operations

### Added
- **Architecture data flow diagram** - Mermaid.js diagram in README.md visualizing RSS → Database → Website pipeline
  - Shows complete flow from RSS feed through HTML parsing to GitHub Pages
  - Highlights database-first architecture (single source of truth)
  - Visualizes HTML parsing complexity (pattern matching, fallbacks)
  - Displays generation pipeline orchestration (rebuild_all.py)
  - Color-coded by component type (source, process, parser, database, output, website)
  - GitHub natively renders Mermaid diagrams in markdown
  - Affects: `README.md`

- **Source normalization system** - Standardizes source names across 13,861 links
  - **Problem:** 1,042 distinct source values with duplicates ("WSJ" vs "Wall Street Journal"), typos ("BLoomberg"), and author attributions ("Matt Levine/Bloomberg")
  - **Impact:** Statistics and source counts were inaccurate (duplicates counted separately)
  - **Solution:**
    1. Created `source_normalizer.py` with canonical domain-to-source mapping and alias normalization
    2. Created `migrate_sources.py` to normalize existing database entries (one-time migration)
    3. Updated `extract.py` to normalize sources during RSS extraction (ongoing)
  - **User preferences implemented:**
    - Keep sections separate (Bloomberg Opinion ≠ Bloomberg, NYTimes Magazine ≠ NYTimes)
    - Prefer abbreviations (WSJ, NYTimes, FT)
    - Normalize authors to publication (Matt Levine/Bloomberg → Bloomberg)
    - Social media = platform name (Twitter, YouTube)
  - **Results:**
    - NULL sources reduced: 823 → 262 (561 filled by parsing URLs, 68% reduction)
    - Distinct sources consolidated: 1,042 → 987 (55 variations merged)
    - Top normalizations: Financial Times→FT (220), ArsTechnica→Ars Technica (71), New York Times→NYTimes (36), Wall Street Journal→WSJ (24)
  - **Remaining:** 262 NULLs from unknown domains (small sites, substacks, sponsor links)
  - Affects: `source_normalizer.py` (new), `migrate_sources.py` (new), `extract.py`

- **Auto-generated category sidebar** - Category sidebar now generated from database
  - **Problem:** Sidebar was static HTML requiring manual updates when categories changed
  - **Solution:**
    1. Created `generate_sidebar()` function in `generate_category_pages.py`
    2. Sidebar generates from database query (all categories, alphabetical)
    3. No link counts in sidebar (would force regeneration on every link addition)
  - **Benefits:**
    - Sidebar updates automatically when categories are added/removed
    - No manual maintenance required
    - Consistent across all pages (category pages and year pages)
  - **Regeneration:** Only when category list changes (rare), not on daily link additions
  - Affects: `generate_category_pages.py`, `docs/_includes/categories/sidebar.html`

### Changed
- **Top Topics now link to category pages** - Status section "Top 3 Topics" are now clickable
  - Added links from homepage status section to category pages
  - Uses same `category_to_slug()` function as category page generation
  - Affects: `status_generator.py`, `docs/index.md`

- **Year pages use sidebar include** - Removed inline sidebar with counts
  - Year pages now use `{% include categories/sidebar.html %}` (consistent with category pages)
  - Removed `get_all_categories_with_counts()` function (no longer needed)
  - Year pages only regenerate when links are added to that year or categories change
  - Sidebar consistency across all pages (no more duplication)
  - Affects: `generate_year_pages.py`, all year page markdown files

### Fixed
- **Category page sidebar not rendering** - Missing layout specification in frontmatter
  - **Problem:** Category pages had sidebar include but Jekyll wasn't applying the layout
  - **Root cause:** Generated pages missing `layout: category` in frontmatter
  - **Solution:** Added `layout: category` to frontmatter in `generate_category_pages.py`
  - Affects: `generate_category_pages.py`, all category page markdown files

## [2.0.1] - 2026-01-09

### Fixed
- **Episode titles restored in generated markdown files** - CMS v2.0.0 broke episode title display
  - **Problem:** Generated showlinks files showed only dates: `**Wednesday, January 07 2026**`
  - **Expected:** Date with episode title: `**Wednesday, January 07 2026 - CES Day 3**`
  - **Root cause:** Database schema had no `episode_title` column, so generators couldn't access episode titles
  - **Solution:**
    1. Added `episode_title TEXT` column to database schema (`db_schema.py`)
    2. Created migration script (`add_episode_title_column.py`) to backfill 13,819 existing links from RSS feed
    3. Updated extraction pipeline (`extract.py`) to capture episode titles from RSS `post.title` field
    4. Updated database writer (`db_writer.py`) to store episode_title in INSERT statements
    5. Updated year page generator (`generate_year_pages.py`) to include episode titles in showlinks headers
  - **Behavior:** Episode titles displayed for showlinks, NOT displayed for longreads (preserves existing format)
  - **Data coverage:** 13,819 of 13,851 links backfilled (32 older episodes not in current RSS feed)
  - Affects: `db_schema.py`, `add_episode_title_column.py` (new), `extract.py`, `db_writer.py`, `generate_year_pages.py`

## [2.0.0] - 2026-01-08

### Changed
- **🚨 BREAKING: Database-first architecture** - SQLite becomes single source of truth
  - **Old flow:** RSS → extract.py → {markdown files, SQLite}
  - **New flow:** RSS → extract.py → SQLite → generators → markdown files
  - All markdown files are now **generated artifacts** (fully regenerable from database)
  - Enables full rebuild capability: delete any markdown file, regenerate from DB
  - Database contains richer data (AI categories) than markdown
  - Affects: `extract.py`, all generator scripts

- **Index.md now fully generated** - No more manual updates for year transitions
  - New `generate_index.py` creates homepage from database
  - Recent vs Archive logic codified: current year = recent, prior years = archive
  - Wrapped reports: (current-1) year in recent during Jan-Nov, current year in Dec
  - Only links to files that exist (defensive programming, no broken links)
  - Integrates status dashboard automatically
  - Affects: `generate_index.py`, `docs/index.md`

### Added
- **Year page generator** - Regenerate all-links-YYYY.md and longreads-YYYY.md from database
  - New `generate_year_pages.py` queries database and creates yearly markdown files
  - Hash-based incremental updates: only writes files if content changed
  - Preserves exact format: Jekyll includes, frontmatter, deprecation notices
  - Handles both showlinks (double newline after header) and longreads (single newline)
  - `--force` flag to regenerate everything (bypasses hash checks)
  - Affects: `generate_year_pages.py`

- **Rebuild orchestrator** - Single command to regenerate all markdown from database
  - New `rebuild_all.py` coordinates all generator scripts
  - Runs in correct order: year pages → categories → wrapped → index
  - Incremental mode (default): skip unchanged files using hash comparison
  - Force mode (`--force`): regenerate everything
  - Reports statistics: files written vs skipped
  - Called automatically by `extract.py` after DB updates
  - Affects: `rebuild_all.py`

### Removed
- **file_updater.py** - Markdown parsing and updating logic no longer needed
  - `extract.py` now writes directly to database instead of markdown
  - Markdown generation delegated to specialized generator scripts
  - Deleted: `file_updater.py`, `test_file_updater.py`

### Migration Notes
- **Existing workflow:** `./extract.py` still works the same way from user perspective
- **New capability:** Can now regenerate any markdown file: `python3 rebuild_all.py`
- **Force full rebuild:** `python3 rebuild_all.py --force`
- **Recovery:** If markdown is corrupted, regenerate from DB: `python3 generate_year_pages.py`
- **Backfill:** `load_db.py` and `markdown_parser.py` kept for recovery scenarios

## [1.5.0] - 2026-01-07

### Added
- **Centralized category definitions** - Single source of truth for all topic categories
  - New `categories.py` module contains `TOPIC_CATEGORIES` list and `TOPIC_KEYWORDS` dict
  - Eliminates duplicate category definitions across codebase (prevents sync issues)
  - All categorization code now imports from central module
  - Added two new categories: "FinTech" and "IPO"
  - Affects: `categories.py`, `claude_categorizer.py`, `status_generator.py`, `test_status_generator.py`

### Changed
- **Category pages for AI-categorized links** - Browse all links by topic
  - New `generate_category_pages.py` script generates static pages for all 12 categories
  - Each category page organized by year (h2) → month (h3) → links (bullets)
  - Links sorted newest-first (blog style: December → January, latest dates first)
  - Jekyll-compatible markdown with front matter and header includes
  - Output: `docs/categories/[category-slug].md` (e.g., `ai-machine-learning.md`)
  - Coverage: 13,833 categorized links across 12 categories
  - Test-driven development: 10 tests covering slug generation, database queries, markdown formatting
  - Categories: AI/ML (1,809), Hardware/Chips (2,396), Other Tech News (1,988), Regulation/Policy (1,371), Social Media (1,195), Security/Privacy (987), Streaming/Entertainment (848), Crypto/Blockchain (782), Cloud/Enterprise (685), E-commerce/Retail (666), Gaming (621), Automotive/Mobility (485)
  - Affects: `generate_category_pages.py`, `test_category_pages.py`, `docs/categories/*.md`, `docs/_includes/categories/header.md`

### Changed
- **Regenerated all longreads files (2022-2025) with complete source attributions**
  - **2025**: All 106 links now have sources (The Verge: 10, NYTimes: 9, Wired: 8, Bloomberg: 8, WSJ: 7)
  - **2024**: All 120 links now have sources (NYTimes: 11, Wired: 11, Bloomberg: 10, The Verge: 10, WSJ: 9)
  - **2023**: All 174 links now have sources (various top sources)
  - **2022**: All 254 links now have sources (various top sources)
  - Previous files had no source attributions (just bare links)
  - Regenerated from RSS feed with consistent formatting
  - Year-end Wrapped reports now show proper source diversity instead of empty tables
  - Added AUTO-GENERATED markers to 2022-2024 files for future updates
  - Affects: `docs/longreads-*.md`, `docs/*-wrapped.md`

### Fixed
- **Pacific timezone handling for RSS feed extraction** - Prevents date mismatches on year boundaries
  - **Problem:** RSS feed times are in UTC but podcast episodes are published in Pacific time. On December 31, 2025 at 11 PM Pacific, the UTC time is January 1, 2026, causing year mismatch when extracting data.
  - **Solution:**
    1. Added Pacific timezone conversion to `file_updater.py` using Python's built-in `zoneinfo`
    2. Convert all feed entry times from UTC to Pacific before comparison
    3. Use Pacific timezone for determining "current year" in all date operations
  - **Impact:** Ensures episodes published late on December 31 Pacific time are correctly classified as the current year, not next year
  - Affects: `file_updater.py`, `extract.py`, `year_wrapped.py`

- **Empty file marker detection in extract.py** - Allows regenerating files from scratch
  - **Problem:** When a file exists with the AUTO-GENERATED marker but no entries, the script incorrectly reported "marker not found"
  - **Solution:** Check if marker actually exists in file content before erroring, allowing empty files to be populated
  - Affects: `extract.py` lines 222-229

## [1.4.0] - 2025-12-31

### Added
- **AI topic insights in year-end Wrapped reports** - Shows category breakdown for each year
  - Added TOP TOPICS section to wrapped reports (console and markdown)
  - Query database for AI category distribution by year
  - Console output: Top 5 topics with percentages and bar charts
  - Markdown output: Top 10 topics with medals for top 3
  - Example (2024): AI/ML 27.6%, Hardware/Chips 18.1%, Regulation/Policy 11.9%
  - Regenerated all wrapped files (2018-2025) with AI insights
  - Affects: `year_wrapped.py`, `docs/*-wrapped.md`

### Changed
- **Automatic AI categorization in RSS extraction** - New links categorized immediately
  - `extract.py` now categorizes new links automatically using Claude API
  - Only categorizes newly inserted links (skips duplicates)
  - Requires ANTHROPIC_API_KEY environment variable (graceful skip if not set)
  - Uses efficient retry logic with strict category validation
  - Cost: ~$0.001 per extraction run (typically 5-10 links per day)
  - Eliminates need to manually run backfill script for new content
  - Affects: `extract.py`

- **Database schema includes AI categorization columns** - No migration needed for new databases
  - Incorporated `ai_category`, `ai_categorized_at`, `ai_model` into base schema
  - Added indexes: `idx_links_ai_category`, `idx_links_ai_categorized_at`
  - New databases have complete schema from the start
  - Obsoletes `add_ai_category_columns.py` migration script (removed)
  - Affects: `db_schema.py`

### Fixed
- **AI categorizer strict category enforcement** - Prevents category name variations
  - **Problem:** Claude API was generating transposed category names (e.g., "Privacy/Security" instead of "Security/Privacy", "Retail/E-commerce" instead of "E-commerce/Retail")
  - **Solution:**
    1. Enhanced prompt with explicit examples of correct vs incorrect category names
    2. Replaced silent fallback with retry logic (max 3 attempts with escalating strictness)
    3. Added `invalid_categories.log` to track attempted invalid categories for review
  - **Implementation:**
    - `categorize_with_retry()` wrapper with automatic retry on `InvalidCategoryError`
    - Stricter prompts on subsequent retries with warning message
    - Invalid attempts logged with timestamp for pattern analysis
  - **Results:** 100% valid categories on backfill (13,833 links), zero invalid attempts
  - Affects: `claude_categorizer.py`, `backfill_ai_categories.py`, `test_backfill.py`

- **Unicode character normalization for JSON parsing** - Handles em-dashes and en-dashes
  - **Problem:** Titles with em-dashes (—, U+2014) caused JSON parsing failures in Claude API responses
  - **Error:** `Expecting ',' delimiter` when parsing titles like "A damn stupid thing to do—the origins of C"
  - **Solution:** Extended `normalize_title()` to convert em-dashes and en-dashes to regular hyphens
  - **Normalization rules:**
    - Em-dash (—, U+2014) → hyphen (-)
    - En-dash (–, U+2013) → hyphen (-)
    - Smart quotes (' ' " ", U+2018-201D) → straight quotes (' ")
    - Markdown escapes (\| \. \# etc.) → unescaped characters
  - All titles now JSON-serializable and parser-safe
  - Affects: `claude_categorizer.py:normalize_title()`

## [1.3.2] - 2025-12-31

### Fixed
- **Status generator timezone display** - Changed "Last Updated" time to use Pacific timezone
  - SQLite stores timestamps in UTC, now properly converts to Pacific (America/Los_Angeles)
  - Displays timezone abbreviation (PST/PDT) in human-readable format
  - ISO datetime attribute includes correct timezone offset (e.g., `-08:00` for PST)
  - Uses Python 3.9+ `zoneinfo` module for timezone handling
  - Affects: `status_generator.py` lines 13, 159-170, 191

- **Homepage navigation links** - Changed all links from `.md` to `.html` extensions
  - Jekyll serves markdown files as `.html`, so navigation links must use `.html` extension
  - Fixed in: Recent Content section (2025 links), Archive section (all years 2024-2018), Wrapped archive (2024-2018)
  - Affects: `docs/index.md` lines 43-96 (all `href` attributes)

- **Python 3.15 deprecation warning** - Fixed date parsing in `file_updater.py:112`
  - Changed from parsing without year (`"%A, %B %d"`) to adding year before parsing
  - Avoids ambiguous leap day parsing and upcoming behavior change in Python 3.15
  - Reference: https://github.com/python/cpython/issues/70647
  - All 16 tests still pass

- **Longreads date parsing with suffix** - Fixed parsing of dates with abbreviated suffix format
  - Longreads dates include suffix like `Friday, December 12 2025 - Fri. 12/12`
  - Parser was failing because suffix contained `/` character, triggering file path detection logic
  - **Root causes:**
    1. Suffix ` - Fri. 12/12` wasn't being stripped before date parsing
    2. File path detection too simple: presence of `/` incorrectly identified date strings as file paths
  - **Fixes applied:**
    1. Centralized suffix stripping logic for both showlinks and longreads (DRY principle)
    2. Improved file path detection: checks for `.md` extension OR (`/` AND not starting with `**`)
  - Added test: `test_parses_longreads_with_year_and_suffix`
  - All 17 file_updater tests + 12 html_parser tests pass (29/29)
  - Resolves: `./extract.py --type longreads` now works correctly

## [1.3.1] - 2025-12-23

### Added
- **Dynamic status section on homepage** - Auto-updating archive statistics and trends
  - **Real-time metrics:** Shows last update time, total archived links (showlinks + longreads)
  - **Top sources:** Displays 3 most-linked sources from last 6 months (Bloomberg, The Verge, WSJ)
  - **Trending topics:** Shows 3 most common topics from last 6 months using keyword categorization
    - 11 topic categories: AI/ML, Crypto, Gaming, Hardware/Chips, Security, Regulation, etc.
    - Keyword-based classification with word boundary matching for accuracy
  - **Automatic updates:** Status regenerates after every `extract.py` run
  - **Implementation:**
    - `status_generator.py` - Database queries, topic categorization, HTML generation
    - `test_status_generator.py` - 17 comprehensive tests (all passing)
    - Integration in `extract.py` to update homepage after successful runs
  - **Visual design:** 3-column responsive grid with cards matching Solarized theme

- **Redesigned homepage navigation** - Modern 3-column grid layout replacing bullet lists
  - **Recent Content section:** 3 featured cards for 2025 show links, longreads, and wrapped
    - Large clickable cards with titles and descriptions
    - Hover effects: 4px lift, animated arrow (→), blue border highlight
    - Full-width cards provide clear call-to-action
  - **Archive section:** Organized 3-column layout (Show Links | Longreads | Wrapped)
    - Consolidated from 2 separate sections (Older Stuff + Wrapped Archive)
    - Year-based lists (2024-2018) in compact columns
    - Cyan headings for visual distinction from Recent Content
    - Subtle hover effects: background highlight + left indent
  - **Responsive design:**
    - Desktop: 3 columns side-by-side
    - Tablet: Stacks to single column
    - Mobile: Optimized padding and font sizes

### Changed
- **Homepage structure:** Semantic HTML with proper `<nav>` elements and ARIA labels
  - `<section class="status-section" aria-labelledby="status-heading">`
  - `<nav class="recent-nav" aria-labelledby="recent-heading">`
  - `<nav class="archive-nav" aria-labelledby="archive-heading">`
  - Maintains WCAG AA accessibility with keyboard navigation and screen reader support

### Technical
- **CSS additions:** 375+ lines of responsive grid styles in `docs/assets/main.scss`
  - Status section: 3-column cards with hover effects and numbered lists
  - Recent nav: Featured cards with animations and pseudo-element arrows
  - Archive nav: 3-column list layout with background hover states
  - Full responsive breakpoints for tablet (768px) and mobile (480px)

### Fixed
- **WCAG 2.1 Level AA compliance achieved** - Critical accessibility improvements
  - **Color contrast fixes:** All text and links now meet WCAG AA requirements (4.5:1+ ratio)
    - Light theme body text: #556873 (5.0:1, was 4.13:1)
    - Light theme links: #1c6fa0 (4.8:1, was 3.41:1)
    - Light theme visited links: #5858a8 (4.6:1, was 4.06:1)
    - Dark theme links: #3ca0e6 (4.9:1, was 4.08:1)
    - Dark theme visited links: #8989d8 (4.6:1, was 3.43:1)
    - Focus indicators: High contrast colors for both themes (4.8:1+)
  - **Empty heading fix:** Added page titles to content pages to eliminate empty `<h1>` tags
    - Example: `all-links-2025.md` now has `title: Show Links 2025`
  - **Skip navigation link:** Added keyboard-accessible skip link for screen reader users
    - Appears on focus, jumps directly to main content
    - Hidden until focused (WCAG 2.4.1 compliance)
  - **Navigation landmarks:** Wrapped navigation lists in semantic `<nav>` elements with ARIA labels
    - Homepage now has three distinct nav regions: "Recent content", "Archive", "Wrapped reports"
  - **Improved ARIA states:** Theme toggle button now announces current state to screen readers
    - Added `aria-pressed` attribute to indicate dark mode on/off state
    - Dynamic label updates: "Switch to dark mode" / "Switch to light mode"

### Documentation
- **Accessibility audit report:** Added comprehensive `ACCESSIBILITY_AUDIT.md`
  - WCAG 2.1 Level AA compliance checklist
  - Color contrast calculations for all color combinations
  - Before/after contrast ratios with specific recommendations
  - Keyboard navigation testing results
  - Screen reader compatibility notes

## [1.3.0] - 2024-12-23

### Added
- **Dark mode theme toggle** - Solarized Dark theme with persistent user preference
  - **Theme switcher button:** Toggle button in top-right of header (☀️/🌙 icons)
  - **CSS custom properties:** Complete theme system using CSS variables for runtime theme switching
  - **Solarized Dark palette:** Authentic dark theme with inverted Solarized colors
    - Background: Deep blue-black (#002b36)
    - Secondary background: Dark blue-gray (#073642)
    - Text: Light gray-blue (#839496)
    - Links: Same blue/cyan/violet accent colors (optimized for both themes)
  - **Smooth transitions:** 0.3s color transitions for seamless theme switching
  - **Persistent preference:** Uses localStorage to remember user's theme choice across sessions
  - **Accessibility:** Proper ARIA labels, keyboard focus states, respects user preferences
  - **Implementation files:**
    - `docs/assets/main.scss` - Theme variables and complete stylesheet (replaces style.scss)
    - `docs/assets/js/theme-toggle.js` - Vanilla JS theme switcher with no dependencies
    - `docs/_includes/header.html` - Updated header with toggle button
  - **No flash of unstyled content:** Theme applied immediately on page load before render

- **Solarized Light theme for GitHub Pages** - Custom visual design replacing default Jekyll styling
  - **Base theme:** minima (clean, technical foundation)
  - **Color scheme:** Solarized Light palette for readability and technical aesthetic
    - Background: Warm off-white (#fdf6e3)
    - Text: Muted gray-blue (#657b83)
    - Links: Blue (#268bd2) with distinct visited state (violet #6c71c4)
    - Accent colors: Full Solarized palette for code, tables, emphasis
  - **Typography:** System font stack for performance, generous line-height (1.6-1.8) for readability
  - **Link-focused design:** Clear visual hierarchy, underlines with transparency, hover states
  - **Table styling:** Clean borders and alternating rows for Wrapped stats pages
  - **Configuration:**
    - `docs/_config.yml` - Jekyll theme configuration
    - `docs/assets/css/style.scss` - Complete Solarized Light stylesheet
    - `docs/Gemfile` - Local development dependencies
  - **Benefits:** Distinctive identity, improved readability, maintains focus on links content
  - **No animations or images** - Clean, technical presentation

## [1.2.1] - 2025-12-21

### Changed
- **Standardized date format in longreads files** - All 8 longreads-*.md files (2018-2025) now use consistent date format
  - **New format:** `**Friday, December 28 2018 - Fri. 12/28**` (matches all-links files)
  - **Previous formats were inconsistent:**
    - 2018-2021: `**Friday, December 28**` (missing year and abbreviated suffix)
    - 2022-2025: `## December 22, 2022` (heading format, missing day of week)
  - **Updated:** 393 dates across 8 files using automated Python script (`update_longreads_dates.py`)
  - **Benefits:** Improved consistency across all documentation, easier date parsing
- **Normalized bullet format in longreads files** - Fixed database parsing compatibility
  - **Previous issue:** 2022-2025 longreads used dash bullets (`-`) while 2018-2021 used asterisks (`*`)
  - **Fix:** Converted 649 dash bullets to asterisks for consistency
  - **Impact:** `markdown_parser.py` now successfully parses ALL longreads files
    - Before: 781 links parseable (2018-2021 only)
    - After: 1,430 links parseable (2018-2025 complete)
  - **Script:** `normalize_longreads_bullets.py`
- **Deprecated master archive file** - Eliminated redundant all-links.md
  - **Previous:** Master archive (all-links.md) contained 2018-2021 data + yearly files for 2022-2025
  - **Now:** All data in yearly files (all-links-2018.md through all-links-2025.md)
  - **Moved:** all-links.md → trash/ (archived)
  - **Updated:** load_db.py now loads only yearly files
  - **Benefits:** No duplicate processing, cleaner import (8 files vs 9), same total data (12,058 showlinks)

### Added
- **SQLite Database + Datasette Support** - Complete dual-output system (markdown + database)
  - **One-time import:** `load_db.py` script imports existing markdown into SQLite
    - 12,058 showlinks imported from all-links-*.md files (2018-2025)
    - 1,736 longreads imported from longreads-*.md files (2018-2025)
    - Total: 13,794 links in database
  - **Schema:** Single `links` table with hybrid date storage
    - TEXT dates (ISO format: YYYY-MM-DD) for human-readable queries
    - INTEGER dates (Unix timestamps) for efficient calculations
    - Columns: date, title, url, source, link_type, episode_date
    - Unique index on (url, date) prevents duplicates
  - **Database modules:**
    - `db_schema.py` - Schema creation with indexes
    - `markdown_parser.py` - Parse markdown bullets into structured data
    - `db_writer.py` - Insert with duplicate detection & date conversion
    - `load_db.py` - CLI for one-time imports
  - **Extract.py integration:** Dual output to markdown AND SQLite
    - `./extract.py` now writes to both docs/*.md and ridehome.db
    - `--skip-db` flag to update markdown only (backward compatibility)
    - Works for both showlinks and longreads
    - Graceful error handling (markdown updates succeed even if DB fails)
  - **Testing:** 11 unit tests for markdown parsing (100% pass rate)
  - **Documentation:** Detailed requirements in `.claude/requirements-sqlite-datasette.md`
  - **Next step:** Datasette configuration (metadata, canned queries) - manual setup

## [1.2.0] - 2025-12-09

### Changed
- **Merged duplicate scripts into unified `extract.py`** - Eliminated 90%+ code duplication
  - **New unified script:** `extract.py` replaces both `showlinks.py` and `longread.py`
  - **Breaking change:** Old scripts deleted; use `extract.py` instead
  - **Backward compatible output:** Print mode produces identical output to old scripts
  - **New CLI interface:**
    - `./extract.py` - Update showlinks (default behavior)
    - `./extract.py --type longreads` - Update longreads
    - `./extract.py --type all` - Update both in single run
    - `./extract.py --print` - Print showlinks to stdout (legacy pipe behavior)
    - `./extract.py --type longreads --print` - Print longreads to stdout
  - **Configuration-driven design:** Type-specific behavior defined in `CONFIGS` dict
    - Output file prefix (`all-links` vs `longreads`)
    - Header template file (`showlinks-header.md` vs `longreads-header.md`)
    - Entry type for parsing (`showlinks` vs `longreads`)
    - Format options (podcast title inclusion, year display, spacing)
  - **Shared functions:**
    - `extract_html_content()` - HTML extraction from feed entries
    - `format_entry()` - Type-agnostic entry formatting
    - `print_mode()` - Stdout output
    - `update_mode()` - File update workflow
    - `insert_entries()` - Markdown file insertion
  - **Type-specific behavior:**
    - Show links: Uses `find_links_section()`, includes podcast title, double newline spacing
    - Longreads: Uses `find_section()` with pattern, date-only header, single newline spacing
  - **Testing:** Validated output matches old scripts byte-for-byte in print mode
  - **Documentation:** Updated CHANGELOG.md and CLAUDE.md to reference `extract.py` throughout

### Removed
- **Deleted duplicate scripts:** `showlinks.py` and `longread.py`
  - Replaced by unified `extract.py` with `--type` flag
  - All functionality preserved with improved interface

## [1.1.0] - 2025-12-09

### Added
- **Automated Markdown File Updates** - Eliminated manual copy/paste workflow
  - New `--update` flag for both `showlinks.py` and `longread.py`
  - **Usage:** `./showlinks.py --update` and `./longread.py --update`
  - **What it does:**
    - Detects new episodes since last update by comparing to top date in existing file
    - Prompts user with preview of new entries before writing
    - Automatically inserts new entries in reverse chronological order
    - Maintains file structure (preserves headers, markers, manual edits)
    - Idempotent - safe to run multiple times per day
  - **New module:** `file_updater.py` with shared utilities
    - `parse_top_date()` - Extracts most recent date from markdown files
    - `find_new_entries()` - Filters feed entries to only new ones (date-only comparison, ignores timestamps)
    - `infer_year_from_context()` - Extracts year from file path (e.g., `all-links-2025.md` → 2025)
    - `group_entries_by_year()` - Groups entries by year for multi-year support
  - **Multi-year file handling:**
    - Automatically detects year boundaries (e.g., Dec 2025 → Jan 2026)
    - Creates new yearly files when needed (e.g., `all-links-2026.md`)
    - Updates multiple year files in single run
    - Proper headers for new files (Jekyll includes, deprecation notice, marker)
  - **Longreads enhancement:** Year now added to date format
    - Old format: `**Friday, December 05**`
    - New format: `**Friday, December 05 2025**`
    - Year inferred from RSS feed `published_parsed` data
    - Backward compatible - stdout mode preserves old format
  - **File markers:** Added `<!-- AUTO-GENERATED CONTENT BELOW -->` to delineate safe insertion zones
  - **Test coverage:** 16 passing unit tests in `test_file_updater.py`
    - Date parsing (showlinks with year, longreads with/without year)
    - New entry detection and filtering
    - Year inference and multi-year grouping
    - Edge cases (missing files, missing markers, malformed dates)
  - **Backward compatibility:** Original stdout behavior preserved
    - `./showlinks.py` → outputs all entries to stdout (unchanged)
    - `./longread.py` → outputs all entries to stdout without year (unchanged)

### Technical Implementation
- **Date comparison fix:** Compares dates only (ignores timestamps)
  - Problem: File stores midnight (00:00:00), feed has specific times (17:31:00)
  - Solution: Convert to `.date()` before comparison
  - Prevents false positives (same-day entries at different times)
- **Shared module pattern:** Follows existing `html_parser.py` approach
  - DRY principle - both scripts use same detection logic
  - Easier to maintain and test
  - Consistent behavior across showlinks and longreads

## [1.0.0] - 2025-12-09

### Added
- **Year Wrapped Report Generator** (`year_wrapped.py`)
  - Spotify Wrapped-style year-end statistics report for any year
  - Command-line interface: `python3 year_wrapped.py 2025` or `python3 year_wrapped.py --year 2024`
  - Supports years 2022-2025 (all available data files)
  - **Dual output format:**
    - Console output with colored ASCII report
    - Automatically generates markdown file at `docs/{year}-wrapped.md`
  - Statistics generated:
    - Episode counts and year coverage percentage (accounts for leap years)
    - Total links shared with per-episode averages
    - Top 10 sources for daily links and longreads with medal emojis (🥇🥈🥉)
    - Big tech company mention counts with ASCII bar charts
  - Tracks 10 major tech companies: Apple, Meta, Google, Netflix, OpenAI, Amazon, Anthropic, Microsoft, Tesla, Nvidia
  - Error handling for missing files and invalid years
  - Year-specific insights in markdown (e.g., "2024 saw Apple dominate headlines", "2025 was the year of AI dominance")
  - Generated all historical wrapped reports: 2022, 2023, 2024, 2025
  - Cross-year analysis: 2024 dominated by Apple (458 mentions) → 2025 shifted to OpenAI (364 mentions) showing AI narrative takeover
- New test file `test_html_parser.py` with test-driven approach for HTML content parsing
- Implemented `find_links_section()` function to extract links from HTML content
  - Handles standard pattern: "Links:" paragraph followed by `<ul>` element
  - Fallback behavior: returns first `<ul>` when no "Links:" paragraph exists (assumes it's show links)
- Comprehensive test coverage for HTML parsing edge cases:
  - Test for explicit "Links:" section extraction
  - Test for single `<ul>` fallback behavior
  - Test for multiple `<ul>` blocks (returns first `<ul>` as showlinks)
  - Test for plain text content (no HTML tags)
  - Test for timestamp pattern matching (ensures "15:35 Longreads" doesn't match)
  - Test for intro paragraph vs standalone header (ensures standalone header is matched)
  - Test for paragraphs ending with period (filters out intro paragraphs)
  - Test for structural matching (paragraph followed by `<ul>`, not just shortest text)
  - Test for multiple paragraphs with `<ul>` next sibling (chooses shortest)
  - Test for no "Links:" header but has "Weekend Longreads" header (returns first `<ul>`)
  - Test for Weekend Longreads section extraction
  - Test for Friday episodes with both regular links AND Weekend Longreads (ensures correct section is found)
- **RSS Pattern Extraction Script** (`extract_rss_patterns.py`)
  - Analyzes entire RSS archive (2,221 episodes) to identify HTML patterns
  - Categorizes episodes by content structure
  - Extracts representative samples for test fixtures
  - Generates `rss_pattern_samples.json` with real-world examples
- **Friday Longreads Analysis Script** (`extract_friday_longreads.py`)
  - Analyzes 299 Friday episodes with Weekend Longreads sections
  - Confirms pattern: Friday episodes have separate "Weekend Longreads Suggestions:" header
  - Generates `friday_longreads_samples.json` with real Friday episode examples
  - Validates that `find_section()` correctly identifies longreads section (not regular links)

### Changed
- Moved old test suite (`test_showlinks.py`, `test_fixtures.py`, `test_integration.py`) to `trash/` folder
- Restarted testing approach from scratch using strict TDD methodology

### Technical Notes
- Using BeautifulSoup with html5lib parser for HTML processing
- Properly handles NavigableString vs Tag distinction in DOM traversal
- All tests passing (12/12)
- Test coverage focuses on `<content:encoded>` HTML parsing, which is created by humans and highly inconsistent

### RSS Analysis Findings
**2,221 episodes analyzed from ridehome.rss:**
- `links_and_sponsors`: 1,011 episodes (45.5%) - most common pattern
- `no_links_at_all`: 581 episodes (26.2%) - **critical edge case**
- `links_and_longreads`: 295 episodes (13.3%)
- `links_only`: 202 episodes (9.1%)
- `single_ul_no_header`: 111 episodes (5.0%)
- `longreads_only`: 14 episodes (0.6%)
- `multiple_ul_no_header`: 7 episodes (0.3%)

**Key insight:** 26% of episodes have no structured links - primarily special episodes like "(BNS)" (Behind the News Stories) and "(Portfolio Profile)". This validates the importance of the "no links found" edge case.

### Refactoring
- Created shared `html_parser.py` module for HTML content parsing
- Generalized `find_section()` function accepts pattern parameter for flexible section finding
- Refactored `showlinks.py` to use shared HTML parser module
  - Removed duplicate HTML parsing logic
  - Simplified code from ~17 lines to ~7 lines
  - Maintained identical output behavior
- Refactored `longread.py` to use shared HTML parser module
  - Now uses `find_section(html, pattern="Weekend Longreads|Longreads Suggestions")`
  - Removed BeautifulSoup and re imports (handled by shared module)
  - Removed unused config.cfg dependency
  - Updated to use same feed URL and content extraction as showlinks.py
  - Simplified from ~15 lines to ~4 lines of parsing logic
  - **Verified working** - successfully extracts all Weekend Longreads sections
- All existing functionality preserved and tested

### Fixed
- **September 5, 2025 Episode Bug** - Timestamp pattern matching issue
  - Problem: Pattern `"Longreads|Suggestions"` incorrectly matched timestamp paragraphs like `"15:35 Longreads"`
  - This caused `longread.py` to extract the wrong section (regular links instead of Weekend Longreads)
  - Solution: Updated pattern to `"Weekend Longreads|Longreads Suggestions"` to be more specific
  - Added test case `test_timestamp_does_not_match_longreads_pattern` to prevent regression
  - Verified fix extracts correct Weekend Longreads section for September 5, 2025 episode

- **August 29, 2025 Episode Bug** - Intro paragraph pattern matching issue
  - Problem: Pattern matched intro paragraphs that mentioned "Weekend Longreads Suggestions" in text, not just standalone headers
  - Example: Intro "...And, of course, the Weekend Longreads Suggestions." was matched instead of header "Weekend Longreads Suggestions"
  - This caused `find_section()` to extract the wrong section (regular links instead of longreads)
  - Initial solution: Choose shortest matching paragraph (headers are short, intro paragraphs are long)
  - Improved solution: Use structural check - choose paragraph whose next sibling is a `<ul>` (more robust than length heuristic)
  - Added test cases: `test_intro_paragraph_does_not_match_when_standalone_header_exists` and `test_chooses_paragraph_followed_by_ul_not_just_shortest`
  - Verified fix extracts correct Weekend Longreads section for August 29, 2025 episode (2 longreads, not 5 regular links)

- **November 26, 2025 Episode Bug** - Multiple paragraphs with `<ul>` next sibling
  - Problem: Both intro paragraph and header paragraph had `<ul>` as next sibling
  - Intro "...the Weekend Longreads Suggestions." → `<ul>` with 6 regular links
  - Header "Weekend Longreads Suggestions:" → `<ul>` with 3 longreads
  - Previous structural-only check returned FIRST paragraph with `<ul>` (intro with 6 links)
  - Solution: Combine both approaches - find paragraphs with `<ul>` next sibling, then choose shortest
  - Added test case: `test_multiple_paragraphs_with_ul_chooses_shortest`
  - Verified fix extracts correct Weekend Longreads section for November 26, 2025 episode (3 longreads, not 6 regular links)

- **November 26, 2025 Showlinks Bug** - No "Links:" header regression
  - Problem: Previous fix for longreads broke showlinks for episodes without explicit "Links:" header
  - November 26 has no "Links:" paragraph, just intro followed by first `<ul>` with 6 regular links
  - Old `find_links_section()` fallback only returned `<ul>` if exactly 1 exists → returned None for multiple `<ul>`
  - This caused "No show links for this episode" message when 6 links actually existed
  - Solution: Changed fallback to return first `<ul>` when no "Links:" header (assumes it's show links)
  - Period filtering: Intro paragraphs ending with '.' are naturally filtered out by shortest-paragraph heuristic
  - Added test cases: `test_paragraph_ending_with_period_is_not_section_header`, `test_returns_first_ul_when_multiple_ul_blocks_and_no_links_paragraph`, `test_returns_first_ul_when_no_links_header_but_has_longreads_header`
  - Verified fix: November 26 now correctly shows 6 showlinks AND 3 longreads

---

**Release Highlights:** This major release represents a complete overhaul of the HTML parsing system with comprehensive test coverage, bug fixes for real-world RSS feed edge cases, and a brand new Year Wrapped report generator. The project now has proper documentation (CLAUDE.md) and follows strict TDD methodology.
