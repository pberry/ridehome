#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Stores the links of recent feed episodes in the database.

The host edits episodes after release, so each run compares every recent
episode with what is stored: new links are added, changed details are
corrected, and nothing is ever deleted. It also brings the sources of all
stored links in line with the lists in sources.py.
"""
import calendar
import os
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from archive import PACIFIC_TZ
from db_schema import create_schema, ensure_schema
from episode_notes import read_notes
from sources import update_stored_sources

# Titles once started with the day: "Wed. 10/03 - Title" or "Friday, July 6, 2018 - Title"
DATE_PREFIX = re.compile(r'^((mon|tue|wed|thu|fri|sat|sun)\w*[.,]*\s*)?(\d+[/.]\d+|\w+\.? \d+, \d{4})\s+-\s+', re.I)

WINDOW = timedelta(days=14)
WARN_WITHIN = timedelta(days=3)


@dataclass
class IngestResult:
    added: int = 0
    corrected: int = 0
    renamed: int = 0                                   # stored links whose source got another name
    changes: list = field(default_factory=list)        # one line per added or corrected link, or renamed source
    unreadable: list = field(default_factory=list)     # recent episodes whose notes promise links we couldn't read
    without_links: list = field(default_factory=list)  # episodes that yielded nothing


@dataclass
class Episode:
    guid: str
    title: str
    published: datetime  # UTC
    links: list          # dicts with keys: title, url, source, link_type
    unreadable: list     # what the notes mention but don't yield: 'links', 'longreads'

    @property
    def date(self):
        """The day the episode came out, in the podcast's timezone"""
        return self.published.astimezone(PACIFIC_TZ).date()

    def __str__(self):
        return f"{self.date} {self.title}"


def ingest_episodes(entries, db_path='ridehome.db', dates=None, dry_run=False, now=None):
    """
    Store the links of the episodes from the last 14 days, or from `dates`.

    With `dry_run`, report the same result without touching the database file.
    """
    now = now or datetime.now(timezone.utc)
    result = IngestResult()

    with closing(_open(db_path, dry_run)) as conn:
        for (old, new), count in update_stored_sources(conn).items():
            result.renamed += count
            result.changes.append(f"~ source of {count} stored: {old} → {new}")

        for entry in sorted(entries, key=lambda entry: entry.published_parsed):
            published = datetime.fromtimestamp(calendar.timegm(entry.published_parsed), timezone.utc)
            if dates:
                if published.astimezone(PACIFIC_TZ).date() not in dates:
                    continue
            elif published < now - WINDOW:
                continue

            episode = _read_episode(entry, published)
            _store(conn, episode, result)
            if not episode.links:
                result.without_links.append(str(episode))
            if episode.unreadable and published > now - WARN_WITHIN:
                result.unreadable.append(f"{episode} ({' and '.join(episode.unreadable)})")
        conn.commit()

    return result


def _open(db_path, dry_run):
    if not dry_run:
        return create_schema(db_path)
    conn = sqlite3.connect(':memory:')
    if os.path.exists(db_path):
        with closing(sqlite3.connect(db_path)) as original:
            original.backup(conn)
    ensure_schema(conn)
    return conn


# Reading an episode

def _read_episode(entry, published):
    notes = read_notes(_notes_html(entry))
    title = DATE_PREFIX.sub('', entry.title, count=1)
    return Episode(entry.id, title, published, notes.links, notes.unreadable)


def _notes_html(entry):
    blocks = entry.get('content') or []
    for block in blocks:
        if block.get('type', '').lower() in ('text/html', 'html'):
            return block.value
    return blocks[0].value if blocks else entry.get('summary', '')


# Storing an episode

def _store(conn, episode, result):
    _claim_links_without_id(conn, episode)
    stored = conn.execute('''
        SELECT id, url, title, source, link_type, date, date_unix, episode_title FROM links
        WHERE episode_guid = ? ORDER BY id
    ''', (episode.guid,)).fetchall()

    # Late links join the episode as it was first stored, even if since renamed or re-dated
    if stored:
        date, date_unix, episode_title = stored[0][5:]
    else:
        date, date_unix, episode_title = str(episode.date), int(episode.published.timestamp()), episode.title

    current_urls = {link['url'] for link in episode.links}
    by_url = {row[1]: row for row in stored}
    by_title = {row[2]: row for row in stored if row[2] and row[1] not in current_urls}

    for link in episode.links:
        if link['url'] in by_url:
            row_id, _, old_title, old_source, old_type = by_url[link['url']][:5]
            if link['title'] and link['title'] != old_title:
                conn.execute('UPDATE links SET title = ? WHERE id = ?', (link['title'], row_id))
                result.corrected += 1
                result.changes.append(f"~ {date} title: {old_title} → {link['title']}")
            if link['source'] and link['source'] != old_source:
                conn.execute('UPDATE links SET source = ? WHERE id = ?', (link['source'], row_id))
                result.corrected += 1
                result.changes.append(f"~ {date} source: {link['title']}: {old_source} → {link['source']}")
            # A longreads header the host adds later turns show links into longreads.
            # A missing one proves nothing: 2020-04-17 is stored right, but its notes no longer yield longreads
            if old_type == 'showlink' and link['link_type'] == 'longread':
                conn.execute('UPDATE links SET link_type = ? WHERE id = ?', (link['link_type'], row_id))
                result.corrected += 1
                result.changes.append(f"~ {date} type: {link['title']}: {old_type} → {link['link_type']}")
        elif link['title'] in by_title:
            row_id, old_url = by_title.pop(link['title'])[:2]
            if conn.execute('UPDATE OR IGNORE links SET url = ? WHERE id = ?', (link['url'], row_id)).rowcount:
                result.corrected += 1
                result.changes.append(f"~ {date} address: {link['title']}: {old_url} → {link['url']}")
        else:
            # An address is stored once per day, so one shared by two episodes stays with the first
            added = conn.execute('''
                INSERT INTO links (date, date_unix, title, url, source, link_type,
                                   episode_date, episode_date_unix, episode_title, episode_guid)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT DO NOTHING
            ''', (date, date_unix, link['title'], link['url'], link['source'], link['link_type'],
                  date, date_unix, episode_title, episode.guid)).rowcount
            if added:
                result.added += 1
                result.changes.append(f"+ {date} {link['link_type']}: {link['title']}")


def _claim_links_without_id(conn, episode):
    """Links stored before episode ids were kept belong to the episode they match by day and address or title"""
    for link in episode.links:
        conn.execute('''
            UPDATE links SET episode_guid = ?
            WHERE episode_guid IS NULL AND date = ? AND (url = ? OR (title = ? AND title != ''))
        ''', (episode.guid, str(episode.date), link['url'], link['title']))
