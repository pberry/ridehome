#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for episode ingest: made-up episodes, a temporary database, no network."""
import calendar
import os
import tempfile
import unittest
from datetime import date, datetime, timezone

import feedparser

from db_schema import create_schema
from episode_ingest import ingest_episodes

NOW = datetime(2026, 11, 12, 20, tzinfo=timezone.utc)


def links(*names):
    """A list of links; each name is a title, or (title, slug) to set the address."""
    pairs = [(n, n.lower().replace(' ', '-')) if isinstance(n, str) else n for n in names]
    return '<ul>' + ''.join(f'<li><a href="https://example.com/{slug}">{title}</a> (WSJ)</li>'
                            for title, slug in pairs) + '</ul>'


def episode(guid, notes, title='An Episode', published='2026-11-10 17:00'):
    """A feed entry. `published` is UTC, as in the feed."""
    when = datetime.strptime(published, '%Y-%m-%d %H:%M')
    return feedparser.FeedParserDict(
        id=guid, title=title, published_parsed=when.timetuple(),
        content=[feedparser.FeedParserDict(type='text/html', value=notes)])


class IngestTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.db = os.path.join(self.dir.name, 'links.db')

    def ingest(self, *entries, **kwargs):
        return ingest_episodes(list(entries), self.db, now=NOW, **kwargs)

    def query(self, sql):
        conn = create_schema(self.db)
        rows = conn.execute(sql).fetchall()
        conn.close()
        return rows

    def titles(self, link_type='showlink'):
        return [t for t, in self.query(f"SELECT title FROM links WHERE link_type = '{link_type}' ORDER BY id")]


class TestSources(IngestTest):
    def one_link(self, credit):
        return episode('e1', f'<ul><li><a href="https://example.com/a">A</a> {credit}</li></ul>')

    def sources(self):
        return [source for source, in self.query('SELECT source FROM links ORDER BY id')]

    def test_later_source_is_picked_up_and_a_removed_one_is_kept(self):
        self.ingest(self.one_link(''))
        self.assertEqual(self.sources(), [None])
        self.assertEqual(self.ingest(self.one_link('(Bloomberg)')).corrected, 1)
        self.assertEqual(self.ingest(self.one_link('(Ming-Chi Kuo)')).corrected, 1)
        self.assertEqual(self.ingest(self.one_link('')).corrected, 0)
        self.assertEqual(self.sources(), ['Ming-Chi Kuo'])

    def test_stored_links_follow_the_lists(self):
        self.ingest(self.one_link('(Bloomberg)'))
        conn = create_schema(self.db)
        conn.execute("UPDATE links SET source = 'Twitter'")
        conn.commit()
        conn.close()
        result = self.ingest(dry_run=True)
        self.assertEqual((result.renamed, self.sources()), (1, ['Twitter']))
        self.assertIn('Twitter → Twitter/X', result.changes[0])
        self.assertEqual((self.ingest().renamed, self.sources()), (1, ['Twitter/X']))
        self.assertEqual(self.ingest().renamed, 0)


class TestStoring(IngestTest):
    def test_stores_show_links_and_longreads(self):
        result = self.ingest(episode('e1', '<p>Links:</p>' + links('A', 'B') + '<p>Weekend Longreads:</p>' + links('C'),
                                     title='Tue. 11/10 - Big News'))
        self.assertEqual((result.added, result.corrected), (3, 0))
        self.assertEqual(self.titles(), ['A', 'B'])
        self.assertEqual(self.titles('longread'), ['C'])
        self.assertEqual(self.query('SELECT DISTINCT date, episode_date, episode_title, episode_guid, source FROM links'),
                         [('2026-11-10', '2026-11-10', 'Big News', 'e1', 'WSJ')])

    def test_date_is_pacific_and_timestamp_is_the_real_moment(self):
        self.ingest(episode('e1', links('A'), published='2026-11-11 06:26'))
        expected = calendar.timegm((2026, 11, 11, 6, 26, 0))
        self.assertEqual(self.query('SELECT date, date_unix, episode_date_unix FROM links'),
                         [('2026-11-10', expected, expected)])

    def test_second_episode_on_a_day_is_stored(self):
        """November 10, 2026: the evening episode was lost"""
        self.ingest(episode('morning', links('A')))
        self.ingest(episode('evening', links('B'), published='2026-11-11 06:26'), episode('morning', links('A')))
        self.assertEqual(self.titles(), ['A', 'B'])

    def test_longreads_only_episode(self):
        self.ingest(episode('e1', '<p>Weekend Longreads:</p>' + links('C')))
        self.assertEqual((self.titles(), self.titles('longread')), ([], ['C']))

    def test_link_in_both_lists_is_stored_once_as_show_link(self):
        self.ingest(episode('e1', '<p>Links:</p>' + links('A') + '<p>Longreads</p>' + links('A', 'C')))
        self.assertEqual((self.titles(), self.titles('longread')), (['A'], ['C']))

    def test_running_again_changes_nothing(self):
        entry = episode('e1', '<p>Links:</p>' + links('A', 'B') + '<p>Longreads</p>' + links('C'))
        self.ingest(entry)
        before = self.query('SELECT * FROM links')
        result = self.ingest(entry)
        self.assertEqual((result.added, result.corrected, result.changes), (0, 0, []))
        self.assertEqual(self.query('SELECT * FROM links'), before)


class TestChangedEpisodes(IngestTest):
    def setUp(self):
        super().setUp()
        self.ingest(episode('e1', links('A', 'B')))

    def test_late_addition(self):
        self.assertEqual(self.ingest(episode('e1', links('A', 'New', 'B'))).added, 1)
        self.assertEqual(self.titles(), ['A', 'B', 'New'])

    def test_corrected_title_keeps_category(self):
        conn = create_schema(self.db)
        conn.execute("UPDATE links SET ai_category = 'Gaming' WHERE title = 'A'")
        conn.commit()
        conn.close()
        result = self.ingest(episode('e1', links(('A fixed', 'a'), 'B')))
        self.assertEqual((result.added, result.corrected), (0, 1))
        self.assertEqual(self.query('SELECT title, ai_category FROM links ORDER BY id'), [('A fixed', 'Gaming'), ('B', None)])

    def test_invisible_characters_are_not_a_change(self):
        """The host's editor adds and drops U+2060 around titles"""
        result = self.ingest(episode('e1', links(('\u2060A\u2060', 'a'), ('\u200bB ', 'b'))))
        self.assertEqual((result.added, result.corrected), (0, 0))

    def test_corrected_address(self):
        result = self.ingest(episode('e1', links(('A', 'moved'), 'B')))
        self.assertEqual((result.added, result.corrected), (0, 1))
        self.assertEqual(self.query('SELECT url FROM links ORDER BY id'),
                         [('https://example.com/moved',), ('https://example.com/b',)])

    def test_removed_link_is_kept(self):
        self.ingest(episode('e1', links('B')))
        self.assertEqual(self.titles(), ['A', 'B'])

    def test_longreads_header_added_later(self):
        """The notes first list a longread among the show links, then under its own header"""
        result = self.ingest(episode('e1', '<p>Links:</p>' + links('A') + '<p>Weekend Longreads:</p>' + links('B')))
        self.assertEqual((result.added, result.corrected), (0, 1))
        self.assertEqual(result.changes, ['~ 2026-11-10 type: B: showlink → longread'])
        self.assertEqual((self.titles(), self.titles('longread')), (['A'], ['B']))

    def test_longreads_stay_longreads_when_their_header_disappears(self):
        """April 17, 2020: the longreads are stored right, but the notes no longer yield them as longreads"""
        self.ingest(episode('e1', '<p>Weekend Longreads:</p>' + links('C')))
        result = self.ingest(episode('e1', '<p>Links:</p>' + links('A', 'B', 'C')))
        self.assertEqual((result.added, result.corrected), (0, 0))
        self.assertEqual(self.titles('longread'), ['C'])

    def test_renamed_and_redated_episode_is_not_stored_twice(self):
        result = self.ingest(episode('e1', links('A', 'B', 'C'), title='Renamed', published='2026-11-11 17:00'))
        self.assertEqual(result.added, 1)
        # A late link joins the episode as it was first stored
        self.assertEqual(self.query('SELECT DISTINCT date, date_unix, episode_title FROM links'),
                         [('2026-11-10', calendar.timegm((2026, 11, 10, 17, 0, 0)), 'An Episode')])


class TestTitles(IngestTest):
    def test_only_a_date_at_the_start_is_dropped(self):
        for title, stored in (
                ('Wed. 10/03 - Presidential Alert - No Action Is Needed', 'Presidential Alert - No Action Is Needed'),
                ('Friday, July 6, 2018 - Memes Are Safe!', 'Memes Are Safe!'),
                ('Monday, Apr. 30, 2018 - The Merger', 'The Merger'),
                ('Mon., 03/04 - USB 4 Wishes', 'USB 4 Wishes'),
                ('(BNS) The Golden Girls - With Christina Warren', '(BNS) The Golden Girls - With Christina Warren'),
                ('Mon. 06/06 \u2013 WWDC 2022', 'Mon. 06/06 \u2013 WWDC 2022')):
            with self.subTest(title=title):
                self.ingest(episode(title, links(title), title=title))
                self.assertIn((stored,), self.query('SELECT episode_title FROM links'))


class TestLinksStoredBeforeIds(IngestTest):
    def test_existing_links_are_claimed_not_duplicated(self):
        self.ingest(episode('e1', links('A', 'B')))
        conn = create_schema(self.db)
        conn.execute('UPDATE links SET episode_guid = NULL')
        conn.commit()
        conn.close()
        result = self.ingest(episode('e1', links('A', ('B', 'moved'))))
        self.assertEqual((result.added, result.corrected), (0, 1))
        self.assertEqual(self.query('SELECT DISTINCT episode_guid FROM links'), [('e1',)])

    def test_same_address_in_two_episodes_on_one_day(self):
        """The database allows an address once per day; the first episode keeps it"""
        result = self.ingest(episode('evening', links('A', 'B'), published='2026-11-11 06:26'),
                             episode('morning', links('A')))
        self.assertEqual(result.added, 2)
        self.assertEqual(self.query('SELECT title, episode_guid FROM links ORDER BY id'), [('A', 'morning'), ('B', 'evening')])

    def test_column_is_added_to_an_older_database(self):
        conn = create_schema(self.db)
        conn.execute('DROP INDEX idx_episode_guid')
        conn.execute('ALTER TABLE links DROP COLUMN episode_guid')
        conn.commit()
        conn.close()
        self.assertEqual(self.ingest(episode('e1', links('A'))).added, 1)


class TestSelection(IngestTest):
    OLD = episode('old', links('Old'), published='2026-10-20 17:00')
    NEW = episode('new', links('New'))

    def test_only_the_last_14_days(self):
        self.ingest(self.OLD, self.NEW)
        self.assertEqual(self.titles(), ['New'])

    def test_named_dates_only(self):
        self.ingest(self.OLD, self.NEW, dates=[date(2026, 10, 20)])
        self.assertEqual(self.titles(), ['Old'])

    def test_dry_run_reports_without_writing(self):
        self.ingest(self.NEW)
        before = self.query('SELECT * FROM links')
        result = self.ingest(episode('new', links('New', 'Newer')), dry_run=True)
        self.assertEqual(result.added, 1)
        self.assertIn('Newer', '\n'.join(result.changes))
        self.assertEqual(self.query('SELECT * FROM links'), before)

    def test_dry_run_without_a_database_creates_none(self):
        self.assertEqual(self.ingest(self.NEW, dry_run=True).added, 1)
        self.assertFalse(os.path.exists(self.db))


class TestEpisodesWithoutLinks(IngestTest):
    def outcome(self, notes, **kwargs):
        result = self.ingest(episode('e1', notes, **kwargs))
        return len(result.unreadable), len(result.without_links)

    def test_mentioned_links_that_cannot_be_read(self):
        self.assertEqual(self.outcome('<p>News.Links</p><p>A story (WSJ)</p>'), (1, 1))

    def test_mentioned_longreads_that_cannot_be_read(self):
        self.assertEqual(self.outcome(links('A') + '<h3>Long reads</h3><p>C</p>'), (1, 0))

    def test_special_without_links_is_only_listed(self):
        self.assertEqual(self.outcome('<p>A chat about startups.</p>', title='(BNS) Special'), (0, 1))

    def test_no_nagging_after_three_days(self):
        self.assertEqual(self.outcome('<p>Links</p><p>None</p>', published='2026-11-08 17:00'), (0, 1))

    def test_readable_episode(self):
        self.assertEqual(self.outcome('<p>Links</p>' + links('A') + '<p>Longreads</p>' + links('B')), (0, 0))


if __name__ == '__main__':
    unittest.main()
