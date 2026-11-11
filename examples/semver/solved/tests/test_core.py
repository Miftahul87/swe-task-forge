import unittest

from semver import compare, newest, parse


class TestCore(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse("1.20.3"), (1, 20, 3))

    def test_numeric_not_lexical(self):
        self.assertEqual(compare("1.10.0", "1.9.0"), 1)

    def test_equal(self):
        self.assertEqual(compare("2.0.0", "2.0.0"), 0)

    def test_newest(self):
        self.assertEqual(newest(["1.2.0", "1.10.0", "1.9.9"]), "1.10.0")
