"""Run a repository's unittest suite in a subprocess and return per-test statuses."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

PASS, FAIL, ERROR, SKIP, MISSING = "PASS", "FAIL", "ERROR", "SKIP", "MISSING"

# Runs inside the repository under test. Kept free of imports from this package so
# the repository cannot influence it by shadowing a module name.
_RUNNER = r'''
import json, sys, unittest
sys.path.insert(0, ".")
out = {}
class R(unittest.TestResult):
    def addSuccess(self, t): out[t.id()] = "PASS"
    def addFailure(self, t, e): out[t.id()] = "FAIL"
    def addError(self, t, e): out[t.id()] = "ERROR"
    def addSkip(self, t, r): out[t.id()] = "SKIP"
    def addExpectedFailure(self, t, e): out[t.id()] = "PASS"
    def addUnexpectedSuccess(self, t): out[t.id()] = "FAIL"
suite = unittest.defaultTestLoader.discover(sys.argv[1], top_level_dir=".")
suite.run(R())
json.dump(out, open(sys.argv[2], "w"))
'''


def run_tests(repo: Path, test_dir: str = "tests", timeout: float = 120.0) -> dict:
    """test id -> status. A suite that crashes or times out returns {'<suite>': 'ERROR'}."""
    with tempfile.TemporaryDirectory() as d:
        runner, out = Path(d) / "runner.py", Path(d) / "out.json"
        runner.write_text(_RUNNER)
        try:
            subprocess.run([sys.executable, "-B", str(runner), test_dir, str(out)], cwd=repo,
                           capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"<suite>": ERROR}
        if not out.exists():
            return {"<suite>": ERROR}
        return json.loads(out.read_text())


def status(results: dict, test_id: str) -> str:
    """Status of one test. A test whose module failed to import counts as MISSING."""
    return results.get(test_id, MISSING)
