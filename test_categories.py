#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for category names, slugs and page addresses, and the homepage's category list."""
import os
import re
import tempfile
import unittest

from categories import CATEGORIES, category_page, category_slug
from fake_links import link
from generate_index import generate_index_content


class TestCategoryIdentity(unittest.TestCase):
    def test_every_category_keeps_its_published_address(self):
        """These addresses are public; changing one breaks links to the site."""
        self.assertEqual({name: category_slug(name) for name in CATEGORIES}, {
            'AI/Machine Learning': 'ai-machine-learning',
            'Automotive/Mobility': 'automotive-mobility',
            'Cloud/Enterprise': 'cloud-enterprise',
            'Crypto/Blockchain': 'crypto-blockchain',
            'E-commerce/Retail': 'e-commerce-retail',
            'FinTech': 'fintech',
            'Gaming': 'gaming',
            'Hardware/Chips': 'hardware-chips',
            'IPO': 'ipo',
            'Other Tech News': 'other-tech-news',
            'Regulation/Policy': 'regulation-policy',
            'Security/Privacy': 'security-privacy',
            'Social Media': 'social-media',
            'Streaming/Entertainment': 'streaming-entertainment',
        })

    def test_page_address_is_relative_to_the_site_root(self):
        self.assertEqual(category_page('Hardware/Chips'), 'categories/hardware-chips.html')


class TestHomepageNavigation(unittest.TestCase):
    def test_lists_categories_with_links_by_their_real_names(self):
        with tempfile.TemporaryDirectory() as folder:
            links = [link(category=category) for category in ('IPO', 'FinTech', 'IPO', None)]
            # A leftover page for a category without links must not be listed
            os.makedirs(os.path.join(folder, 'docs', 'categories'))
            open(os.path.join(folder, 'docs', 'categories', 'retired.md'), 'w').close()

            page = generate_index_content(links, os.path.join(folder, 'docs'))

        column = page.split('<h3>Categories</h3>')[1].split('</ul>')[0]
        self.assertEqual(re.findall(r'<a href="(.*?)">(.*?)</a>', column),
                         [('categories/fintech.html', 'FinTech'), ('categories/ipo.html', 'IPO')])

    def test_years_come_from_the_links(self):
        with tempfile.TemporaryDirectory() as docs:
            # A leftover page for a year without links must not be listed
            open(os.path.join(docs, 'all-links-2017.md'), 'w').close()
            page = generate_index_content(
                [link(date='2026-01-05'), link(date='2025-12-30'), link(date='2025-12-19', link_type='longread')], docs)

        self.assertEqual(re.findall(r'(all-links-\d+|longreads-\d+)\.html', page),
                         ['all-links-2026', 'longreads-2025', 'all-links-2025'])


if __name__ == '__main__':
    unittest.main()
