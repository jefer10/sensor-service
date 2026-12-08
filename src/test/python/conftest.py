"""Shared helpers for the tests of the CI scripts in .github/scripts."""

import importlib.util
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[3] / ".github" / "scripts"


def load_script(file_name: str):
    """Import a script whose file name contains hyphens and is not importable by name."""
    path = SCRIPTS_DIR / file_name
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
