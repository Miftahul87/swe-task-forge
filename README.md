# swe-task-forge

[![ci](https://github.com/Miftahul87/swe-task-forge/actions/workflows/ci.yml/badge.svg)](https://github.com/Miftahul87/swe-task-forge/actions/workflows/ci.yml)

Build, validate and score **SWE-bench style task instances**: a repository at
a buggy commit, a problem statement, a gold patch, a test patch, and the lists
of tests that must go from failing to passing (`FAIL_TO_PASS`) and stay
passing (`PASS_TO_PASS`).

Writing such an instance by hand is error-prone. The usual defects are a fix
that no test exercises, a "failing" test that already passes, a test list that
has drifted from what the tests really do, a flaky test, or a problem
statement that contains the answer. This tool derives the test lists by
running the tests and then checks for each of those defects.

Standard library only. Needs `git` on the PATH (for `git apply`).

## Install

```bash
pip install git+https://github.com/Miftahul87/swe-task-forge
swe-forge --help
```

Python 3.11+. You can also run it from a checkout with `python -m`.

## What it does

```
forge build     two directory trees (buggy, fixed+tests)  ->  instance
forge validate  instance  ->  14 checks, each with a reason when it fails
forge evaluate  instance + candidate patch  ->  resolved or not, per-test detail
```

### The 14 validation checks

| check | catches |
|---|---|
| schema | missing fields or repository snapshot |
| gold_patch_leaves_tests_alone | a fix that edits tests |
| test_patch_only_touches_tests | a test patch that smuggles in source changes |
| problem_statement_present | empty or one-line statement |
| statement_does_not_contain_the_fix | added lines of the gold patch pasted into the statement |
| base_suite_is_green | a repository that is already failing before the task |
| patches_apply | patches that do not apply to the base snapshot |
| fail_to_pass_not_empty | a fix that no test checks |
| fail_to_pass_fails_before_fix | a listed test that passes without the fix |
| fail_to_pass_passes_after_fix | a gold patch that does not fix the issue |
| pass_to_pass_stays_green | a listed regression test that is not green on both sides |
| fix_breaks_nothing | a gold patch that breaks an existing test |
| lists_match_observed_behaviour | test lists that differ from what the tests do |
| results_are_deterministic | flaky tests (the whole cycle is re-run `--reruns` times) |

### Scoring a candidate patch

A candidate is **resolved** when every `FAIL_TO_PASS` and `PASS_TO_PASS` test
passes. The candidate cannot influence the tests: after it is applied, the
test directory is restored from the base snapshot and the test patch is
applied on top, so deleting or rewriting tests does not help.

## Measured results

Four example instances are included (`examples/` holds the sources,
`instances/` the built output). All figures below come from running the tool;
`results/validate.json` has the full check output.

| instance | bug | source files in fix | FAIL_TO_PASS | PASS_TO_PASS | valid |
|---|---|---|---|---|---|
| intervals | touching intervals not merged | 1 | 2 | 5 | 14/14 |
| lru | reads do not refresh recency | 1 | 1 | 5 | 14/14 |
| semver | pre-release tags ignored | 1 | 5 (new test file) | 4 | 14/14 |
| csvlite | quoting broken on read and write | 2 | 4 | 4 | 14/14 |

The examples are small on purpose: they exercise the toolchain (a new test
file, a multi-file fix, a test that the patch adds but that already passes).
They are not meant to be hard for a model.

The test suite then breaks instances on purpose and checks that validation and
scoring notice:

* 9 kinds of bad instance are each rejected by the check that names the defect
  (no-op fix, untested fix, stale test list, fix that edits tests, fix with a
  regression, leaked statement, red base suite, flaky test, non-applying patch)
* a partial fix is not resolved, and the report shows which target tests it did fix
* a fix that passes all target tests but breaks an old one is not resolved
* a candidate that deletes the failing tests and adds a trivial one is not resolved
* empty, garbage and non-applying patches are reported as not applied

## Quick start

```bash
python -m unittest discover -s unit_tests -t .          # about 7 s
python -m forge build examples/* --out instances
python -m forge validate instances/* --report report.json
python -m forge evaluate instances/lru --patch gold       # exit code 0 = resolved
python -m forge evaluate instances/lru --patch my.patch
```

### Making your own instance

Create a directory with

```
my-task/
  base/         the repository with the bug, tests passing
  solved/       the same repository with the fix and the new or changed tests
  problem.md    the issue text the solver will see
```

and run `python -m forge build my-task --out instances`. Files under `tests/`
go into the test patch, everything else into the gold patch, and the two test
lists are filled in from an actual before/after run. Then run `validate`.

## Instance format

```
instances/<id>/
  instance.json   instance_id, problem_statement, patch, test_patch,
                  FAIL_TO_PASS, PASS_TO_PASS, test_dir
  repo/           the repository at the base commit
```

Field names follow SWE-bench. The difference is that the repository snapshot
is stored next to the instance instead of being referenced by a commit hash.

## Known limitations

* **Python `unittest` projects only.** Tests are discovered with
  `unittest` in `tests/`. There is no pytest, no other language, and no
  per-instance dependency installation or Docker image.
* **No sandbox.** Repository tests run as a normal subprocess of the current
  user. Only build and evaluate instances and patches you trust, or run the
  tool inside a container.
* **Flakiness is sampled, not proven absent.** The check re-runs the cycle a
  few times. While writing the tests, a fixture that alternated pass/fail on
  every run slipped past the determinism check because each cycle runs the
  suite twice (it was still rejected, as a regression). A period-3 fixture is
  caught. Raise `--reruns` for suites you do not trust.
* **The leak check is literal.** It looks for added lines of the gold patch
  inside the statement. A paraphrased solution is not detected.
* **Text files only**, UTF-8. Binary files in a repository are not supported.
* Verified locally on Python 3.11 and 3.13 on Linux.

## Layout

```
forge/patching.py   directory snapshots, patch creation, git apply
forge/testrun.py    per-test results from a subprocess
forge/instance.py   build, validate, evaluate
examples/           four source projects (base/, solved/, problem.md)
instances/          the instances built from them
unit_tests/         17 tests, including the deliberately broken instances
results/            validation report for the shipped instances
```

## License

MIT
