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


class TestQuoting(unittest.TestCase):
    def test_parse_quoted_comma(self):
        self.assertEqual(parse_line('1,"Smith, John",paid'), ["1", "Smith, John", "paid"])

    def test_parse_escaped_quote(self):
        self.assertEqual(parse_line('"say ""hi""",x'), ['say "hi"', "x"])

    def test_format_quotes_when_needed(self):
        self.assertEqual(format_row(["a,b", 'c"d', "e"]), '"a,b","c""d",e')

    def test_round_trip_with_special_characters(self):
        row = ["Smith, John", 'the "big" one', "", "plain"]
        self.assertEqual(parse_line(format_row(row)), row)
