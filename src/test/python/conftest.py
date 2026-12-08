"""Shared fixtures for the tests of the CI scripts in .github/scripts."""

import importlib.util
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[3] / ".github" / "scripts"
# The scripts import ci_paths as a sibling module, as they do when run by the workflow.
sys.path.insert(0, str(SCRIPTS_DIR))


def load_script(file_name: str):
    """Import a script whose file name contains hyphens and is not importable by name."""
    path = SCRIPTS_DIR / file_name
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def ci_dirs(tmp_path, monkeypatch):
    """Simulate a runner: a checkout as working directory plus RUNNER_TEMP."""
    workspace = tmp_path / "workspace"
    runner_temp = tmp_path / "runner-temp"
    workspace.mkdir()
    runner_temp.mkdir()
    monkeypatch.setenv("GITHUB_WORKSPACE", str(workspace))
    monkeypatch.setenv("RUNNER_TEMP", str(runner_temp))
    monkeypatch.chdir(workspace)
    return workspace, runner_temp
