"""Compare semantic versions."""


def parse(version):
    core = version.split("-", 1)[0]
    return tuple(int(part) for part in core.split("."))


def _prerelease_key(version):
    if "-" not in version:
        return (1,)                      # a release sorts after all its pre-releases
    parts = []
    for ident in version.split("-", 1)[1].split("."):
        parts.append((0, int(ident), "") if ident.isdigit() else (1, 0, ident))
    return (0, tuple(parts))


def compare(a, b):
    """Return -1, 0 or 1 as a is lower than, equal to or higher than b."""
    pa, pb = (parse(a), _prerelease_key(a)), (parse(b), _prerelease_key(b))
    return (pa > pb) - (pa < pb)


def newest(versions):
    best = None
    for v in versions:
        if best is None or compare(v, best) > 0:
            best = v
    return best
