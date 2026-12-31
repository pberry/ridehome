# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python-based RSS feed parser that extracts links from "The Ride Home" podcast feed and generates static markdown pages for a GitHub Pages site. The project parses inconsistent HTML content from RSS feeds and categorizes links into two types: daily show links and Friday "Weekend Longreads" suggestions.

**Status:** Actively updated.

## Key Commands

### Environment Setup
```bash
# Pull latest (includes ridehome.db — committed to repo for CI portability)
git pull

# Install dependencies (if needed)
uv sync
```

**Note:** `ridehome.db` is committed to the repository so any machine can run the scripts after a `git pull`. The daily GitHub Actions workflow keeps it up to date automatically. Always `git pull` before running scripts locally to avoid re-processing already-seen entries.

### Running Scripts
```bash
# Daily update: store links from recent episodes, categorize, rebuild the site
uv run ./extract.py

# Show what would be added or corrected, without saving
uv run ./extract.py --dry-run

# Process the episodes from specific days, however old
uv run ./extract.py --date 2026-11-10 2026-01-30

# Rebuild the pages from the database (not the Wrapped reports)
uv run rebuild_all.py

# Write year-end Wrapped reports (Spotify Wrapped style). Calls Claude, about 10-20 cents a year
uv run year_wrapped.py 2025
uv run year_wrapped.py 2024 2025     # Several years
```

### Testing
```bash
# Run notes parsing tests
uv run python test_episode_notes.py

# Run the whole suite
uv run python -m unittest discover -p "test_*.py"

# Run specific test class
uv run python test_episode_notes.py TestShowLinks

# Run single test
uv run python test_episode_notes.py TestShowLinks.test_list_below_links_header
```

## Architecture

### Core Flow: Feed → Database → Markdown Pages

1. **Command** (`extract.py`): downloads `https://feeds.megaphone.fm/ridehome` (three attempts, then the run fails), then runs ingest, categorization and the rebuild

2. **Episode ingest** (`episode_ingest.py`): from feed episodes to stored links
   - Considers the episodes from the last 14 days on every run, or those named with `--date`
   - Matches episodes by feed id (`episode_guid`), because titles and dates change and two episodes can share a day
   - The host edits notes after release: new links are added, a changed title, address, source or link type is corrected, nothing is deleted
   - Warns when recent notes mention links or longreads but none could be read

   - Source names live in `sources.py`. To merge or rename one, edit its lists; the next run applies them to every stored link
   - The name in the notes wins over the address, and an unlisted name is stored exactly as written. Sections (Bloomberg Opinion) keep their own name

3. **Notes parsing** (`episode_notes.py`): the notes are **created by humans** and **highly inconsistent**
   - `read_notes(html)` returns the links, and which sections the notes mention but don't yield. Everything known about how the host writes notes belongs here
   - Uses BeautifulSoup with html5lib parser for robustness

4. **Site build** (`rebuild_all.py`): `build_site()` writes every page in `docs/` whose content changed, and returns what was written, unchanged or failed
   - `archive.py` reads every link once, newest first, and is the only reader that knows the columns, the order and what counts as one episode. Pages get those links and never query the database
   - The `generate_*.py` modules only return text; add a page by adding it to `_pages()`
   - `page_text.py` writes links and other text from the notes onto pages, escaped. Stored titles and sources are plain text; never put one on a page directly. A test builds the whole site and a Wrapped report with hostile text to check this
   - Page tests use made-up links from `fake_links.py`, no database. Pass `today` where a page depends on the date
   - A page that fails keeps its previous version, the rest are written, and the daily run fails naming it. The workflow still commits, so new links are never lost
   - The same data must give the same text (no timestamps or random ids), or every run commits a change
   - The Source Trends chart: `source_race_plot.py` writes a data table (`_includes/source-race.html`), `docs/assets/js/source-race.js` draws from it
   - Wrapped reports are not part of the build

5. **Wrapped** (`year_wrapped.py`): `count_year()` counts a year of the archive's links, `write_report()` writes `docs/YYYY-wrapped.md`
   - Only runs on request, never daily. Run it again after the last episode of the year
   - `claude_summarizer.py` makes the Claude call for the closing paragraph; tests pass a fake `summarize` instead
   - The paragraph is worded anew on every run, so check it against the titles in the diff before committing
   - If Claude can't answer, the command fails and the existing report stays

### Link Categorization

- `link_categorizer.py` owns the job: find every uncategorized link, ask, match answers by number, retry up to 3 times, save, report leftovers
- `claude_categorizer.py` only makes the Claude call; tests pass a fake `ask` instead, so they need no API key
- `extract.py` stores show links and longreads, categorizes once, then builds the site on every run
- Never store a guess: a link without a usable answer stays uncategorized and the next run retries it. "Other Tech News" is a real answer, not a default (see `GLOSSARY.md`)
- Leftovers show up as a warning on the GitHub Actions run, which stays green so new links are still committed

### Critical Parsing Logic

**The usual layout has no "Links:" header.** Since July 2025 about 80% of the episodes with links go straight from the intro to the list. Before that, most had "Links:".

**The header decides what a list holds.** The header is the paragraph directly above the list, if it has at most 60 characters. Longer ones are the host's intro.
1. Starts with "Sponsor" or "Classified": ignored. A sponsor's address is never a link, even when it is the only list
2. Mentions "longread(s)" and doesn't start with a timestamp ("15:35 Longreads"): longreads. The last one wins
3. Ends in "Links": show links. All of them count ("WWDC Links:" and "Non-WWDC Links:"), but under a repeated header only the later list, because the first was always mislabeled sponsors
4. If no list has a "Links" header, the first remaining list is the show links

About a quarter of all episodes have no links at all, such as "(BNS)" Behind the News Stories.

### Test-Driven Development Approach

**Test file:** `test_episode_notes.py` - Notes in, links out. Most cases come from real episodes and name the date

**Key test categories:**
- Standard cases (explicit headers with `<ul>` lists)
- Edge cases (plain text content, no HTML tags)
- Structural ambiguity (multiple `<ul>` blocks, which is correct?)
- Pattern matching bugs (timestamps, intro paragraphs, period-ending sentences)

**Real bugs captured in tests:**
- September 5, 2025: Timestamp "15:35 Longreads" matched instead of "Weekend Longreads"
- August 29, 2025: Intro paragraph matched instead of standalone header
- November 26, 2025: Multiple paragraphs with `<ul>` next sibling (intro vs header)
- November 26, 2025: No "Links:" header broke showlinks extraction

## Working with Episode Notes

**When modifying `episode_notes.py`:**
1. Check if there's already a test case for your scenario in `test_episode_notes.py`
2. If not, add a test case FIRST (TDD approach). Test through `read_notes`, not its helpers
3. Run tests after ANY changes: `uv run python test_episode_notes.py`
4. Verify against real RSS feed data: `uv run ./extract.py --dry-run`. For a change to the rules, compare old and new results over the whole feed

## RSS Feed Analysis

**Feed statistics (2,221 episodes analyzed in late 2025; most newer episodes have no "Links:" header):**
- `links_and_sponsors`: 1,011 episodes (45.5%)
- `no_links_at_all`: 581 episodes (26.2%) - critical edge case
- `links_and_longreads`: 295 episodes (13.3%)
- `links_only`: 202 episodes (9.1%)
- `single_ul_no_header`: 111 episodes (5.0%)
- `longreads_only`: 14 episodes (0.6%)
- `multiple_ul_no_header`: 7 episodes (0.3%)

**Friday longreads pattern:** 299 Friday episodes have separate "Weekend Longreads Suggestions:" section that appears AFTER regular show links.

## Output Files

**Generated markdown files:**
- `docs/all-links-YYYY.md` - Show links by year
- `docs/longreads-YYYY.md` - Friday longreads by year
- Format: Date header + bulleted list of links converted from HTML

**Headers:**
- `docs/_includes/showlinks-header.md` - Prepended to show links output
- `docs/_includes/longreads-header.md` - Prepended to longreads output

## Development Workflow

**Making changes to parsing logic:**
1. Read CHANGELOG.md to understand bug history
2. Run existing tests: `uv run python test_episode_notes.py`
3. Add new test case if needed
4. Modify code
5. Run tests again
6. Verify against real RSS data
7. Update CHANGELOG.md with fix details

**Historical context:**
- Original test suite was scrapped and restarted from scratch using strict TDD
- Old tests are in `trash/` directory
- Current test suite is based on real RSS feed bugs, not hypothetical scenarios

**After Task Completion:**
1. Updated CHANGELOG.md to give context for what was done.
2. Use normal semantic versioning to determing what kind of bump is needed to the version number.
3. Always leave an Unreleased area
