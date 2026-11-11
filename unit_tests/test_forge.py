import json
import shutil
import tempfile
import unittest
import uuid
from pathlib import Path

from forge import build, evaluate, load, validate
from forge.patching import apply_patch, make_patch, snapshot

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = sorted(p for p in (ROOT / "examples").iterdir() if p.is_dir())


def build_example(name: str, out: Path) -> Path:
    ex = ROOT / "examples" / name
    return build(ex / "base", ex / "solved", (ex / "problem.md").read_text(), out, name)


def failed(report: dict) -> set:
    return {c["name"] for c in report["checks"] if not c["ok"]}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="forge-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def edit(self, inst_dir: Path, **changes) -> None:
        path = inst_dir / "instance.json"
        inst = json.loads(path.read_text())
        inst.update(changes)
        path.write_text(json.dumps(inst))

    def candidate(self, inst_dir: Path, edits: dict) -> str:
        """A patch that applies {path: (old, new)} replacements (new=None deletes the file)."""
        before = snapshot(inst_dir / "repo")
        after = dict(before)
        for path, change in edits.items():
            if change is None:
                del after[path]
            else:
                old, new = change
                self.assertIn(old, after.get(path, old))
                after[path] = after.get(path, old).replace(old, new)
        return make_patch(before, after)


class TestExamples(Base):
    def test_every_example_builds_validates_and_is_resolved_by_its_gold_patch(self):
        for ex in EXAMPLES:
            d = build_example(ex.name, self.tmp)
            rep = validate(d)
            self.assertTrue(rep["valid"], f"{ex.name}: {failed(rep)}")
            self.assertTrue(evaluate(d, load(d)["patch"])["resolved"], ex.name)

    def test_committed_instances_match_a_fresh_build(self):
        for ex in EXAMPLES:
            fresh = load(build_example(ex.name, self.tmp))
            committed = load(ROOT / "instances" / ex.name)
            for key in ("patch", "test_patch", "FAIL_TO_PASS", "PASS_TO_PASS"):
                self.assertEqual(fresh[key], committed[key], f"{ex.name}.{key}")

    def test_gold_patch_makes_base_identical_to_solved(self):
        for ex in EXAMPLES:
            d = build_example(ex.name, self.tmp)
            repo = self.tmp / f"co-{ex.name}"
            shutil.copytree(d / "repo", repo)
            inst = load(d)
            self.assertTrue(apply_patch(repo, inst["test_patch"])[0])
            self.assertTrue(apply_patch(repo, inst["patch"])[0])
            self.assertEqual(snapshot(repo), snapshot(ex / "solved"))


class TestValidatorCatchesBadInstances(Base):
    def test_fix_that_fixes_nothing(self):
        d = build_example("intervals", self.tmp)
        noop = self.candidate(d, {"intervals.py": ('"""Closed integer intervals."""',
                                                   '"""Closed intervals."""')})
        self.edit(d, patch=noop)
        self.assertIn("fail_to_pass_passes_after_fix", failed(validate(d, reruns=1)))

    def test_untested_fix(self):
        d = build_example("lru", self.tmp)
        self.edit(d, FAIL_TO_PASS=[])
        bad = failed(validate(d, reruns=1))
        self.assertIn("fail_to_pass_not_empty", bad)
        self.assertIn("lists_match_observed_behaviour", bad)

    def test_fail_to_pass_entry_that_already_passes(self):
        d = build_example("lru", self.tmp)
        inst = load(d)
        self.edit(d, FAIL_TO_PASS=inst["FAIL_TO_PASS"] + inst["PASS_TO_PASS"][:1],
                  PASS_TO_PASS=inst["PASS_TO_PASS"][1:])
        self.assertIn("fail_to_pass_fails_before_fix", failed(validate(d, reruns=1)))

    def test_gold_patch_that_edits_tests(self):
        d = build_example("semver", self.tmp)
        inst = load(d)
        self.edit(d, patch=inst["patch"] + inst["test_patch"])
        self.assertIn("gold_patch_leaves_tests_alone", failed(validate(d, reruns=1)))

    def test_fix_that_breaks_an_existing_test(self):
        d = build_example("intervals", self.tmp)
        broken = self.candidate(d, {"intervals.py": [
            "if out and lo < out[-1][1]:", "if out and lo <= out[-1][1] + 100:"]})
        self.edit(d, patch=broken)
        bad = failed(validate(d, reruns=1))
        self.assertIn("fix_breaks_nothing", bad)
        self.assertIn("pass_to_pass_stays_green", bad)

    def test_statement_that_pastes_the_fix(self):
        d = build_example("semver", self.tmp)
        inst = load(d)
        leak = next(ln[1:].strip() for ln in inst["patch"].splitlines()
                    if ln.startswith("+") and len(ln.strip()) > 40)
        self.edit(d, problem_statement=inst["problem_statement"] + "\nHint: " + leak + "\n")
        self.assertIn("statement_does_not_contain_the_fix", failed(validate(d, reruns=1)))

    def test_repository_that_is_red_before_the_task(self):
        d = build_example("lru", self.tmp)
        (d / "repo/tests/test_red.py").write_text(
            "import unittest\n\nclass T(unittest.TestCase):\n    def test_x(self):\n"
            "        self.fail('already broken')\n")
        self.assertIn("base_suite_is_green", failed(validate(d, reruns=1)))

    def test_flaky_test(self):
        marker = Path(tempfile.gettempdir()) / f"forge-flaky-{uuid.uuid4().hex}"
        self.addCleanup(lambda: marker.unlink(missing_ok=True))
        base, solved = self.tmp / "b", self.tmp / "s"
        shutil.copytree(ROOT / "examples/lru/base", base)
        shutil.copytree(ROOT / "examples/lru/solved", solved)
        (solved / "tests/test_flaky.py").write_text(      # passes on every third run
            "import unittest\nfrom pathlib import Path\n\nclass T(unittest.TestCase):\n"
            f"    def test_alternates(self):\n        p = Path({str(marker)!r})\n"
            "        n = int(p.read_text()) if p.exists() else 0\n"
            "        p.write_text(str(n + 1))\n        self.assertEqual(n % 3, 0)\n")
        d = build(base, solved, (ROOT / "examples/lru/problem.md").read_text(), self.tmp, "flaky")
        self.assertIn("results_are_deterministic", failed(validate(d, reruns=3)))

    def test_patch_that_does_not_apply(self):
        d = build_example("lru", self.tmp)
        self.edit(d, patch=load(d)["patch"].replace("return default", "return nothing"))
        self.assertIn("patches_apply", failed(validate(d, reruns=1)))


class TestEvaluate(Base):
    def test_partial_fix_is_not_resolved(self):
        d = build_example("semver", self.tmp)
        partial = self.candidate(d, {"semver.py": [
            "    pa, pb = parse(a), parse(b)\n",
            "    pa, pb = (parse(a), '-' not in a), (parse(b), '-' not in b)\n"]})
        rep = evaluate(d, partial)
        self.assertTrue(rep["applied"])
        self.assertFalse(rep["resolved"])
        self.assertIn("PASS", rep["fail_to_pass"].values())      # it does fix some of them
        self.assertTrue(all(s == "PASS" for s in rep["pass_to_pass"].values()))

    def test_fix_with_a_regression_is_not_resolved(self):
        d = build_example("intervals", self.tmp)
        rep = evaluate(d, self.candidate(d, {"intervals.py": [
            "if out and lo < out[-1][1]:", "if out and lo <= out[-1][1] + 100:"]}))
        self.assertTrue(all(s == "PASS" for s in rep["fail_to_pass"].values()))
        self.assertFalse(rep["resolved"])

    def test_editing_the_tests_does_not_help(self):
        d = build_example("lru", self.tmp)
        cheat = self.candidate(d, {
            "tests/test_lru.py": None,
            "tests/test_easy.py": ["", "import unittest\n\nclass T(unittest.TestCase):\n"
                                       "    def test_ok(self):\n        pass\n"]})
        rep = evaluate(d, cheat)
        self.assertTrue(rep["applied"])
        self.assertFalse(rep["resolved"])

    def test_patch_that_does_not_apply_and_empty_patch(self):
        d = build_example("lru", self.tmp)
        for patch in ("", "this is not a patch\n",
                      load(d)["patch"].replace("return default", "return nothing")):
            rep = evaluate(d, patch)
            self.assertFalse(rep["applied"])
            self.assertFalse(rep["resolved"])


class TestPatching(Base):
    def test_added_deleted_and_no_trailing_newline_files_round_trip(self):
        before = {"keep.txt": "a\nb\nc\n", "gone.txt": "bye\n", "edit.txt": "one\ntwo"}
        after = {"keep.txt": "a\nb\nc\n", "new/deep.txt": "hello\n", "edit.txt": "one\n2\nthree"}
        repo = self.tmp / "r"
        for path, text in before.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text)
        ok, msg = apply_patch(repo, make_patch(before, after))
        self.assertTrue(ok, msg)
        self.assertEqual(snapshot(repo), after)


if __name__ == "__main__":
    unittest.main()
