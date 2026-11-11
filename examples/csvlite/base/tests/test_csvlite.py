import unittest

from csvlite import format_row, parse_line


class TestPlain(unittest.TestCase):
    def test_parse_plain(self):
        self.assertEqual(parse_line("a,b,c\n"), ["a", "b", "c"])

    def test_parse_empty_fields(self):
        self.assertEqual(parse_line("a,,"), ["a", "", ""])

    def test_format_plain(self):
        self.assertEqual(format_row(["a", 1, 2.5]), "a,1,2.5")

    def test_plain_round_trip(self):
        self.assertEqual(parse_line(format_row(["x", "y z", ""])), ["x", "y z", ""])
