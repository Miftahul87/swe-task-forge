"""Create and apply unified diffs between directory snapshots."""
from __future__ import annotations

import difflib
import re
import subprocess
from pathlib import Path

SKIP_DIRS = {"__pycache__", ".git", ".pytest_cache"}


def snapshot(root: Path) -> dict:
    """Relative posix path -> text for every file under root."""
    out = {}
    for p in sorted(Path(root).rglob("*")):
        if p.is_file() and not SKIP_DIRS & set(p.relative_to(root).parts) and p.suffix != ".pyc":
            out[p.relative_to(root).as_posix()] = p.read_text(encoding="utf-8")
    return out


def _body(a: str, b: str) -> list:
    al, bl = a.splitlines(keepends=True), b.splitlines(keepends=True)
    out = []
    for line in list(difflib.unified_diff(al, bl, n=3))[2:]:
        if line.endswith("\n"):
            out.append(line)
        else:                                   # last line of a file with no newline
            out.append(line + "\n\\ No newline at end of file\n")
    return out


def make_patch(before: dict, after: dict, select=lambda path: True) -> str:
    """A git-style patch that turns ``before`` into ``after`` for the selected paths."""
    chunks = []
    for path in sorted(set(before) | set(after)):
        a, b = before.get(path), after.get(path)
        if a == b or not select(path):
            continue
        chunks.append(f"diff --git a/{path} b/{path}\n")
        if a is None:
            chunks.append("new file mode 100644\n--- /dev/null\n" + f"+++ b/{path}\n")
        elif b is None:
            chunks.append("deleted file mode 100644\n" + f"--- a/{path}\n+++ /dev/null\n")
        else:
            chunks.append(f"--- a/{path}\n+++ b/{path}\n")
        chunks.extend(_body(a or "", b or ""))
    return "".join(chunks)


def files_in_patch(patch: str) -> list:
    return sorted(set(re.findall(r"^diff --git a/(\S+) b/\S+$", patch, flags=re.M)))


def added_lines(patch: str) -> list:
    return [ln[1:] for ln in patch.splitlines() if ln.startswith("+") and not ln.startswith("+++")]


def apply_patch(repo: Path, patch: str) -> tuple:
    """Apply with ``git apply``. Returns (ok, message). An empty patch is not ok."""
    if not patch.strip():
        return False, "empty patch"
    proc = subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=repo, input=patch,
                          text=True, capture_output=True)
    return proc.returncode == 0, proc.stderr.strip()
