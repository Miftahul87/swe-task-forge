"""Compare semantic versions."""


def parse(version):
    core = version.split("-", 1)[0]
    return tuple(int(part) for part in core.split("."))


def compare(a, b):
    """Return -1, 0 or 1 as a is lower than, equal to or higher than b."""
    pa, pb = parse(a), parse(b)
    return (pa > pb) - (pa < pb)


def newest(versions):
    best = None
    for v in versions:
        if best is None or compare(v, best) > 0:
            best = v
    return best
