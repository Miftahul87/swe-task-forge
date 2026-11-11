"""Instance format, building, validation and evaluation.

An instance is a directory::

    <instance_id>/
        instance.json     problem statement, gold patch, test patch, test lists
        repo/             the repository at the base commit (the buggy state)

The fields follow SWE-bench: ``patch`` is the gold fix, ``test_patch`` adds or
changes tests, ``FAIL_TO_PASS`` are tests the fix must turn green and
``PASS_TO_PASS`` are tests that must stay green.
"""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from .patching import added_lines, apply_patch, files_in_patch, make_patch, snapshot
from .testrun import PASS, run_tests, status

FIELDS = ("instance_id", "problem_statement", "patch", "test_patch", "FAIL_TO_PASS",
          "PASS_TO_PASS", "test_dir")


def is_test_path(path: str, test_dir: str = "tests") -> bool:
    return path == test_dir or path.startswith(test_dir + "/")


def load(inst_dir: Path) -> dict:
    inst = json.loads((Path(inst_dir) / "instance.json").read_text())
    inst["_dir"] = str(inst_dir)
    return inst


class _Checkout:
    """A throwaway copy of the base repository."""

    def __init__(self, inst: dict):
        self.tmp = tempfile.mkdtemp(prefix="forge-")
        self.repo = Path(self.tmp) / "repo"
        shutil.copytree(Path(inst["_dir"]) / "repo", self.repo)

    def __enter__(self):
        return self.repo

    def __exit__(self, *exc):
        shutil.rmtree(self.tmp, ignore_errors=True)


def _pre_post(inst: dict, timeout: float) -> tuple:
    """Test results with the test patch only, and with test patch plus gold patch."""
    with _Checkout(inst) as repo:
        ok, msg = apply_patch(repo, inst["test_patch"])
        if not ok:
            raise ValueError(f"test patch does not apply: {msg}")
        pre = run_tests(repo, inst["test_dir"], timeout)
        ok, msg = apply_patch(repo, inst["patch"])
        if not ok:
            raise ValueError(f"gold patch does not apply: {msg}")
        post = run_tests(repo, inst["test_dir"], timeout)
    return pre, post


def derive_lists(pre: dict, post: dict) -> tuple:
    f2p = sorted(t for t, s in post.items() if s == PASS and status(pre, t) != PASS)
    p2p = sorted(t for t, s in post.items() if s == PASS and status(pre, t) == PASS)
    return f2p, p2p


def build(base: Path, solved: Path, problem: str, out_dir: Path, instance_id: str,
          test_dir: str = "tests", timeout: float = 120.0) -> Path:
    """Build an instance from a buggy tree and a fixed tree that also has the new tests."""
    before, after = snapshot(base), snapshot(solved)
    inst_dir = Path(out_dir) / instance_id
    if inst_dir.exists():
        shutil.rmtree(inst_dir)
    (inst_dir / "repo").mkdir(parents=True)
    for path, text in before.items():
        dst = inst_dir / "repo" / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(text, encoding="utf-8")
    inst = {"instance_id": instance_id, "problem_statement": problem.strip() + "\n",
            "patch": make_patch(before, after, lambda p: not is_test_path(p, test_dir)),
            "test_patch": make_patch(before, after, lambda p: is_test_path(p, test_dir)),
            "FAIL_TO_PASS": [], "PASS_TO_PASS": [], "test_dir": test_dir, "_dir": str(inst_dir)}
    pre, post = _pre_post(inst, timeout)
    inst["FAIL_TO_PASS"], inst["PASS_TO_PASS"] = derive_lists(pre, post)
    del inst["_dir"]
    (inst_dir / "instance.json").write_text(json.dumps(inst, indent=1) + "\n")
    return inst_dir


def validate(inst_dir: Path, reruns: int = 3, timeout: float = 120.0) -> dict:
    """Run every check. Returns {'valid': bool, 'checks': [{'name', 'ok', 'detail'}]}."""
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        return ok

    def done():
        return {"instance_id": inst.get("instance_id"), "valid": all(c["ok"] for c in checks),
                "checks": checks}

    inst = load(inst_dir)
    missing = [f for f in FIELDS if f not in inst]
    if not check("schema", not missing and (Path(inst_dir) / "repo").is_dir(),
                 f"missing: {missing}" if missing else ""):
        return done()
    td = inst["test_dir"]
    gold_files, test_files = files_in_patch(inst["patch"]), files_in_patch(inst["test_patch"])
    bad = [f for f in gold_files if is_test_path(f, td)]
    check("gold_patch_leaves_tests_alone", gold_files and not bad, f"touches {bad}" if bad else "")
    bad = [f for f in test_files if not is_test_path(f, td)]
    check("test_patch_only_touches_tests", test_files and not bad, f"touches {bad}" if bad else "")
    check("problem_statement_present", len(inst["problem_statement"].split()) >= 15,
          "fewer than 15 words")
    leaked = [ln.strip() for ln in added_lines(inst["patch"])
              if len(ln.strip()) >= 25 and ln.strip() in inst["problem_statement"]]
    check("statement_does_not_contain_the_fix", not leaked, f"leaks: {leaked[:2]}")

    with _Checkout(inst) as repo:
        base = run_tests(repo, td, timeout)
    red = sorted(t for t, s in base.items() if s != PASS)
    check("base_suite_is_green", base and not red, f"failing at base: {red[:3]}")

    try:
        pre, post = _pre_post(inst, timeout)
    except ValueError as ex:
        check("patches_apply", False, str(ex))
        return done()
    check("patches_apply", True)

    f2p, p2p = inst["FAIL_TO_PASS"], inst["PASS_TO_PASS"]
    check("fail_to_pass_not_empty", len(f2p) > 0, "the fix is not tested")
    bad = [t for t in f2p if status(pre, t) == PASS]
    check("fail_to_pass_fails_before_fix", not bad, f"already passing: {bad[:3]}")
    bad = [t for t in f2p if status(post, t) != PASS]
    check("fail_to_pass_passes_after_fix", not bad, f"still failing: {bad[:3]}")
    bad = [t for t in p2p if status(pre, t) != PASS or status(post, t) != PASS]
    check("pass_to_pass_stays_green", not bad, f"not green on both sides: {bad[:3]}")
    regress = sorted(t for t, s in pre.items() if s == PASS and status(post, t) != PASS)
    check("fix_breaks_nothing", not regress, f"regressions: {regress[:3]}")
    df2p, dp2p = derive_lists(pre, post)
    check("lists_match_observed_behaviour", (df2p, dp2p) == (sorted(f2p), sorted(p2p)),
          f"undeclared or stale entries: {sorted(set(df2p + dp2p) ^ set(f2p + p2p))[:3]}")

    flaky = set()
    for _ in range(max(0, reruns - 1)):
        pre2, post2 = _pre_post(inst, timeout)
        flaky |= {t for t in set(pre) | set(pre2) if status(pre, t) != status(pre2, t)}
        flaky |= {t for t in set(post) | set(post2) if status(post, t) != status(post2, t)}
    check("results_are_deterministic", not flaky, f"flaky over {reruns} runs: {sorted(flaky)[:3]}")
    return done()


def evaluate(inst_dir: Path, candidate_patch: str, timeout: float = 120.0) -> dict:
    """Score a candidate patch. Resolved means all FAIL_TO_PASS and PASS_TO_PASS tests pass.

    The candidate cannot influence the tests: after it is applied, the test
    directory is restored from the base repository and the test patch is applied.
    """
    inst = load(inst_dir)
    td = inst["test_dir"]
    with _Checkout(inst) as repo:
        applied, msg = apply_patch(repo, candidate_patch)
        if not applied:
            return {"instance_id": inst["instance_id"], "applied": False, "resolved": False,
                    "detail": msg, "fail_to_pass": {}, "pass_to_pass": {}}
        shutil.rmtree(repo / td, ignore_errors=True)
        shutil.copytree(Path(inst["_dir"]) / "repo" / td, repo / td)
        ok, msg = apply_patch(repo, inst["test_patch"])
        if not ok:
            raise ValueError(f"test patch does not apply to base tests: {msg}")
        res = run_tests(repo, td, timeout)
    f2p = {t: status(res, t) for t in inst["FAIL_TO_PASS"]}
    p2p = {t: status(res, t) for t in inst["PASS_TO_PASS"]}
    resolved = all(s == PASS for s in list(f2p.values()) + list(p2p.values()))
    return {"instance_id": inst["instance_id"], "applied": True, "resolved": resolved,
            "detail": "", "fail_to_pass": f2p, "pass_to_pass": p2p}
