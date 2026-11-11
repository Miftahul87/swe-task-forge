"""Closed integer intervals."""


def merge(intervals):
    """Merge overlapping or touching closed intervals and return them sorted."""
    out = []
    for lo, hi in sorted(intervals):
        if out and lo <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], hi))
        else:
            out.append((lo, hi))
    return out


def total_length(intervals):
    """Total length covered by the intervals, counting overlaps once."""
    return sum(hi - lo for lo, hi in merge(intervals))
