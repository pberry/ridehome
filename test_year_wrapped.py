"""Regression tests for the generation date on yearly Wrapped reports."""
import re
import unittest
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from year_wrapped import PACIFIC_TZ, generate_markdown_report


class TestGeneratedDate(unittest.TestCase):
    def test_generated_date_above_statistics(self):
        stats = {
            'year': 2024,
            'daily_dates': 1,
            'daily_links': 2,
            'longreads_dates': 0,
            'longreads_links': 0,
            'daily_sources': Counter({'Example': 2}),
            'longreads_sources': Counter(),
            'ai_categories': Counter(),
            'company_mentions': [],
            'total_days_in_year': 366,
        }
        # Midnight UTC is still the previous day in the podcast's timezone.
        now = datetime(2026, 12, 28, 1, tzinfo=timezone.utc)
        with patch('year_wrapped.datetime') as clock:
            clock.now.side_effect = lambda tz=None: now.astimezone(tz or timezone.utc)
            markdown = generate_markdown_report(stats)
        clock.now.assert_called_once_with(PACIFIC_TZ)
        self.assertIn('_Generated 12/27/26_', markdown)
        self.assertLess(markdown.index('_Generated '), markdown.index('## 📅 Episodes'))
        self.assertEqual(markdown.count('_Generated '), 1)
        self.assertIn('_Data source: docs/all-links-2024.md and docs/longreads-2024.md_', markdown)

    def test_existing_reports_show_generation_date_before_statistics(self):
        reports = sorted(Path(__file__).parent.glob('docs/*-wrapped.md'))
        self.assertTrue(reports)
        for report in reports:
            with self.subTest(report=report.name):
                markdown = report.read_text(encoding='utf-8')
                self.assertEqual(len(re.findall(r'^_Generated \d{2}/\d{2}/\d{2}_$', markdown, re.M)), 1)
                self.assertLess(markdown.index('_Generated '), markdown.index('## 📅 Episodes'))
                self.assertIn('_Data source:', markdown)
