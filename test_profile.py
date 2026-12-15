import unittest
from datetime import date, timedelta

from PIL import Image

from profile import Card, activity, stats


class ProfileTests(unittest.TestCase):
    def test_replacing_avatar_changes_art(self):
        first, second = Card(), Card()
        first.portrait(Image.new('RGB', (80, 80), 'red'))
        second.portrait(Image.new('RGB', (120, 80), 'blue'))
        self.assertNotEqual(first.im.crop((100, 100, 400, 400)).tobytes(),
                            second.im.crop((100, 100, 400, 400)).tobytes())

    def test_exclude_fork_popularity(self):
        repos = [dict(fork=True, stargazers_count=99, forks_count=100),
                 dict(fork=False, stargazers_count=3, forks_count=2)]
        self.assertEqual([v for _, v in stats(dict(followers=7, following=9), repos)],
                         [2, 1, 3, 2, 7, 9])

    def test_public_calendar(self):
        start = date(2025, 1, 1)
        days = ''.join(f'<td data-level="{i%5}" data-date="{start+timedelta(days=i)}"></td>'
                       for i in range(365))
        total, data = activity('1,234 contributions in the last year' + days)
        self.assertEqual((total, len(data), data[start]), (1234, 365, 0))

    def test_reject_incomplete_calendar(self):
        with self.assertRaises(ValueError):
            activity('15 contributions in the last year')
