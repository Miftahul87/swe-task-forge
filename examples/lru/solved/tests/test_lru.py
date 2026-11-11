import unittest

from lru import LRUCache


class TestLRU(unittest.TestCase):
    def test_put_and_get(self):
        c = LRUCache(2)
        c.put("a", 1)
        self.assertEqual(c.get("a"), 1)
        self.assertIsNone(c.get("missing"))

    def test_evicts_oldest_insert(self):
        c = LRUCache(2)
        for k in "abc":
            c.put(k, k)
        self.assertEqual(c.keys(), ["b", "c"])

    def test_put_existing_key_refreshes_it(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.put("a", 3)
        c.put("c", 4)
        self.assertEqual(c.keys(), ["a", "c"])

    def test_capacity_must_be_positive(self):
        with self.assertRaises(ValueError):
            LRUCache(0)

    def test_get_counts_as_use(self):
        c = LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        c.get("a")
        c.put("c", 3)
        self.assertEqual(c.keys(), ["a", "c"])
        self.assertIsNone(c.get("b"))

    def test_get_of_missing_key_does_not_insert(self):
        c = LRUCache(2)
        c.get("nope")
        self.assertEqual(len(c), 0)


if __name__ == "__main__":
    unittest.main()
