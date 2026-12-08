"""Confine the files a CI script reads or writes to the directories the workflow owns.

The scripts receive paths as command-line arguments. Resolving them and checking the
result against an allow-list prevents path traversal (``../``), absolute paths and
symbolic links from reaching files outside the checkout or the runner's temporary
directory, even if a script is invoked with untrusted arguments.
"""

import os
from pathlib import Path


def workspace_root() -> str:
    """Return the resolved checkout directory (GitHub Actions or the current directory)."""
    return os.path.realpath(os.environ.get("GITHUB_WORKSPACE") or os.getcwd())


def ci_roots() -> list[str]:
    """Return the checkout and, on a runner, its temporary directory."""
    roots = [workspace_root()]
    runner_temp = os.environ.get("RUNNER_TEMP")
    if runner_temp:
        roots.append(os.path.realpath(runner_temp))
    return roots


def confined_path(raw_path: str, roots: list[str]) -> Path:
    """Resolve ``raw_path`` and reject it unless it lies inside one of ``roots``."""
    candidate = os.path.realpath(raw_path)
    for root in roots:
        try:
            inside = os.path.commonpath([root, candidate]) == root
        except ValueError:  # Different drives on Windows: never inside.
            inside = False
        if inside:
            return Path(candidate)
    raise ValueError(f"Path outside the allowed CI directories: {raw_path}")
