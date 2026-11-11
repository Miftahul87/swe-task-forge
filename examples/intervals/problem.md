merge() leaves touching intervals unmerged

The docstring of `intervals.merge` says it merges overlapping *or touching* closed
intervals, but two intervals that share only an endpoint come back separately:

    >>> merge([(1, 2), (2, 3)])
    [(1, 2), (2, 3)]

Expected `[(1, 3)]`. Since the intervals are closed, the point 2 belongs to both.
