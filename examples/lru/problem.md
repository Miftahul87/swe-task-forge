LRUCache evicts entries that were just read

Reading a key should count as using it. With a cache of capacity 2:

    c = LRUCache(2)
    c.put("a", 1); c.put("b", 2)
    c.get("a")
    c.put("c", 3)

I expect "b" to be evicted because "a" was used more recently, but "a" is the one
that disappears. It looks like only writes update the order.
