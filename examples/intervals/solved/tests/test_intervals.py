import unittest

from intervals import merge, total_length


class TestMerge(unittest.TestCase):
    def test_overlapping(self):
        self.assertEqual(merge([(1, 5), (3, 8)]), [(1, 8)])

    def test_disjoint_and_unsorted(self):
        self.assertEqual(merge([(10, 12), (1, 2)]), [(1, 2), (10, 12)])

    def test_empty(self):
        self.assertEqual(merge([]), [])

    def test_nested(self):
        self.assertEqual(merge([(1, 10), (2, 3)]), [(1, 10)])

    def test_touching_intervals_are_merged(self):
        self.assertEqual(merge([(1, 2), (2, 3)]), [(1, 3)])

    def test_chain_of_touching_intervals(self):
        self.assertEqual(merge([(5, 6), (1, 2), (2, 5)]), [(1, 6)])


class TestTotalLength(unittest.TestCase):
    def test_overlap_counted_once(self):
        self.assertEqual(total_length([(0, 4), (2, 6)]), 6)
