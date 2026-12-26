import unittest
from labels import normalize_label

class LabelTests(unittest.TestCase):
    def test_trim_and_collapse(self):
        self.assertEqual(normalize_label("  Hello\t  World \n"), "Hello World")
    def test_preserve_case(self):
        self.assertEqual(normalize_label("  Mixed CASE  "), "Mixed CASE")
    def test_unicode_whitespace(self):
        self.assertEqual(normalize_label("A\u2003\u00a0B"), "A B")
    def test_blank_rejected(self):
        for value in ("", " \t\n"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_label(value)
    def test_idempotent(self):
        value = normalize_label("  A   B  ")
        self.assertEqual(normalize_label(value), value)

if __name__ == "__main__":
    unittest.main()
