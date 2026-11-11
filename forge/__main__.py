"""Command line: build, validate, evaluate."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .instance import build, evaluate, load, validate


def _build_example(ex: Path, out: Path) -> Path:
    return build(ex / "base", ex / "solved", (ex / "problem.md").read_text(), out, ex.name)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="forge")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build an instance from <dir>/base, <dir>/solved, problem.md")
    b.add_argument("source", nargs="+", type=Path)
    b.add_argument("--out", type=Path, default=Path("instances"))
    v = sub.add_parser("validate", help="run every check on built instances")
    v.add_argument("instance", nargs="+", type=Path)
    v.add_argument("--reruns", type=int, default=3)
    v.add_argument("--report", type=Path)
    e = sub.add_parser("evaluate", help="score a candidate patch against an instance")
    e.add_argument("instance", type=Path)
    e.add_argument("--patch", required=True, help="patch file, or 'gold' for the instance's own fix")
    a = ap.parse_args(argv)

    if a.cmd == "build":
        for src in a.source:
            d = _build_example(src, a.out)
            inst = load(d)
            print(f"built {d}  FAIL_TO_PASS={len(inst['FAIL_TO_PASS'])} "
                  f"PASS_TO_PASS={len(inst['PASS_TO_PASS'])}")
        return 0
    if a.cmd == "validate":
        reports = [validate(d, a.reruns) for d in a.instance]
        for rep in reports:
            print(f"{'VALID  ' if rep['valid'] else 'INVALID'} {rep['instance_id']}")
            for c in rep["checks"]:
                if not c["ok"]:
                    print(f"    failed {c['name']}: {c['detail']}")
        if a.report:
            a.report.write_text(json.dumps(reports, indent=1) + "\n")
        return 0 if all(r["valid"] for r in reports) else 1
    patch = load(a.instance)["patch"] if a.patch == "gold" else Path(a.patch).read_text()
    rep = evaluate(a.instance, patch)
    print(json.dumps(rep, indent=1))
    return 0 if rep["resolved"] else 1


if __name__ == "__main__":
    sys.exit(main())
