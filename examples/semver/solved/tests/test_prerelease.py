import unittest

from semver import compare, newest


class TestPrerelease(unittest.TestCase):
    def test_prerelease_is_lower_than_release(self):
        self.assertEqual(compare("1.0.0-rc.1", "1.0.0"), -1)

    def test_numeric_identifiers_compare_as_numbers(self):
        self.assertEqual(compare("1.0.0-rc.10", "1.0.0-rc.2"), 1)

    def test_numeric_identifier_is_lower_than_text(self):
        self.assertEqual(compare("1.0.0-1", "1.0.0-alpha"), -1)

    def test_shorter_prerelease_is_lower(self):
        self.assertEqual(compare("1.0.0-alpha", "1.0.0-alpha.1"), -1)

    def test_newest_prefers_the_release(self):
        self.assertEqual(newest(["1.0.0-rc.2", "1.0.0", "1.0.0-rc.10"]), "1.0.0")
