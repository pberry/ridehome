#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Content for the homepage, index.md; rebuild_all.py writes the file.
Builds recent/archive navigation based on current year.
Show links and longreads years come from the links, Wrapped years from the docs folder.
"""
import os
from pathlib import Path
from datetime import date

import archive
from archive import group_by_episode
from categories import category_page
from generate_category_pages import get_all_categories
from page_text import escape_html, link_html
from status_generator import get_status_data, format_status_section


def get_most_recent_episode(links):
    """Return the show links of the most recent episode that has a title, or an empty list."""
    shows = [link for link in links if link.link_type == 'showlink' and link.episode_title]
    return next(iter(group_by_episode(shows).values()), [])


def find_years(links, docs_dir='docs'):
    """
    Return the years that have a page of each kind, newest first.

    The build writes a show links and a longreads page for every year with such
    links. Wrapped reports are written on request, so only the folder knows them.
    """
    wrapped = {path.stem.removesuffix('-wrapped') for path in Path(docs_dir).glob('*-wrapped.md')}
    years = {
        'showlinks': {link.year for link in links if link.link_type == 'showlink'},
        'longreads': {link.year for link in links if link.link_type == 'longread'},
        'wrapped': {int(year) for year in wrapped if year.isdigit()},
    }
    return {kind: sorted(found, reverse=True) for kind, found in years.items()}


def format_recent_shows_section(links):
    """
    Format Recent Shows section with robot/bubble styling.

    Args:
        links: show links of one episode, from get_most_recent_episode()

    Returns:
        str: HTML for Recent Shows section
    """
    if not links:
        return ''

    parts = []
    parts.append('<section class="recent-shows">')
    parts.append('  <h2>Most Recent Episode</h2>')

    # Format date
    date_obj = date.fromisoformat(links[0].date)
    formatted_date = date_obj.strftime('%A, %B %d, %Y')

    parts.append(f'  <h3>{formatted_date} - {escape_html(links[0].episode_title)}</h3>')
    parts.append('  <ul>')

    for link in links:
        item = link_html(link)
        if link.source and link.category:
            item += f' &mdash; 🤖 <a href="{category_page(link.category)}" class="ai-category">{link.category}</a>'
        parts.append(f'    <li>{item}</li>')

    parts.append('  </ul>')
    parts.append('</section>')
    parts.append('')

    return '\n'.join(parts)


def determine_recent_wrapped_year(today):
    """
    Determine which wrapped year should be in "recent" section.

    Returns:
        int or None: Year for recent wrapped, or None if none should be recent
    """
    if today.month < 12:  # Jan-Nov
        return today.year - 1
    else:  # December
        return today.year


def generate_index_content(links, docs_dir='docs', today=None):
    """
    Generate complete index.md content from the archive's links.

    Returns:
        str: Complete index.md markdown content
    """
    today = today or archive.today()
    current_year = links[0].year if links else today.year

    existing = find_years(links, docs_dir)

    # Get most recent episode
    recent_episode = get_most_recent_episode(links)
    recent_shows_section = format_recent_shows_section(recent_episode)

    # Get status section
    status_data = get_status_data(links, today)
    status_section = format_status_section(status_data)

    # Build index content
    parts = []

    # Header
    parts.append('')
    parts.append('[The Ride Home](https://www.ridehome.info/show/techmeme-ride-home/) now has a proper web site and [RSS feed](https://rss.art19.com/techmeme-ridehome).')
    parts.append('')

    # Recent Shows section (NEW - at top)
    if recent_shows_section:
        parts.append(recent_shows_section)

    # Recent Content section
    parts.append('<nav class="recent-nav" aria-labelledby="recent-heading">')
    parts.append('  <h2 id="recent-heading">Recent Content</h2>')
    parts.append('  <div class="nav-grid">')

    # Add current year showlinks (if exists)
    if current_year in existing['showlinks']:
        parts.append('    <a href="all-links-{}.html" class="nav-card">'.format(current_year))
        parts.append('      <h3>Show Links {}</h3>'.format(current_year))
        parts.append('      <p class="nav-description">Daily tech news links from The Ride Home podcast</p>')
        parts.append('    </a>')

    # Add most recent longreads (if exists)
    if existing['longreads']:
        recent_longreads_year = existing['longreads'][0]
        parts.append('    <a href="longreads-{}.html" class="nav-card">'.format(recent_longreads_year))
        parts.append('      <h3>Longreads {}</h3>'.format(recent_longreads_year))
        parts.append('      <p class="nav-description">Weekend reading recommendations from Friday episodes</p>')
        parts.append('    </a>')

    # Add recent wrapped (if exists)
    recent_wrapped_year = determine_recent_wrapped_year(today)
    if recent_wrapped_year and recent_wrapped_year in existing['wrapped']:
        parts.append('    <a href="{}-wrapped.html" class="nav-card">'.format(recent_wrapped_year))
        parts.append('      <h3>{} Wrapped</h3>'.format(recent_wrapped_year))
        parts.append('      <p class="nav-description">Year in review with top sources and topics</p>')
        parts.append('    </a>')

    parts.append('  </div>')
    parts.append('</nav>')
    parts.append('')

    # Status section (moved below Recent Content)
    parts.append(status_section)
    parts.append('')

    # Source race chart (only if it has been generated)
    if os.path.exists(os.path.join(docs_dir, '_includes', 'source-race.html')):
        parts.append('{% include source-race.html %}')
        parts.append('')

    # Archive section
    parts.append('<nav class="archive-nav" aria-labelledby="archive-heading">')
    parts.append('  <h2 id="archive-heading">Archive</h2>')
    parts.append('  <div class="archive-grid">')

    # Show Links column
    parts.append('    <div class="archive-column">')
    parts.append('      <h3>Show Links</h3>')
    parts.append('      <ul>')
    for year in existing['showlinks']:
        if year < current_year:  # Archive = everything before current year
            parts.append('        <li><a href="all-links-{}.html">{}</a></li>'.format(year, year))
    parts.append('      </ul>')
    parts.append('    </div>')

    # Longreads column
    parts.append('    <div class="archive-column">')
    parts.append('      <h3>Longreads</h3>')
    parts.append('      <ul>')

    # Archive longreads (skip the most recent one if it's in "recent" section)
    recent_longreads_year = existing['longreads'][0] if existing['longreads'] else None
    for year in existing['longreads']:
        if year != recent_longreads_year:  # Don't duplicate recent entry
            parts.append('        <li><a href="longreads-{}.html">{}</a></li>'.format(year, year))

    # Special longreads files
    special_longreads = [
        ('longreads.html', 'Pre-2018'),
        ('coronavirus-daily-briefing.html', 'COVID-19 Archive')
    ]
    for href, label in special_longreads:
        file_path = os.path.join(docs_dir, href.replace('.html', '.md'))
        if os.path.exists(file_path):
            parts.append('        <li><a href="{}">{}</a></li>'.format(href, label))

    parts.append('      </ul>')
    parts.append('    </div>')

    # Wrapped column
    parts.append('    <div class="archive-column">')
    parts.append('      <h3>Wrapped</h3>')
    parts.append('      <ul>')

    # Archive wrapped (exclude recent wrapped year)
    for year in existing['wrapped']:
        if year != recent_wrapped_year:
            parts.append('        <li><a href="{}-wrapped.html">{}</a></li>'.format(year, year))

    parts.append('      </ul>')
    parts.append('    </div>')

    # Categories column
    parts.append('    <div class="archive-column">')
    parts.append('      <h3>Categories</h3>')
    parts.append('      <ul>')

    for category in get_all_categories(links):
        parts.append(f'        <li><a href="{category_page(category)}">{category}</a></li>')

    parts.append('      </ul>')
    parts.append('    </div>')

    parts.append('  </div>')
    parts.append('</nav>')
    parts.append('')
    parts.append('')

    return '\n'.join(parts)
