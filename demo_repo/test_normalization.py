import unittest
from normalization import normalize_display_name

class NormalizationTests(unittest.TestCase):
    def test_strips_outer_space(self):
        self.assertEqual(normalize_display_name('  Ada  '), 'Ada')
