"""Path confinement shared by the CI scripts."""

import os

import pytest

from ci_paths import ci_roots, confined_path, workspace_root


def test_relative_path_inside_the_checkout_is_accepted(ci_dirs):
    workspace, _ = ci_dirs
    (workspace / "helm").mkdir()

    assert confined_path("helm/values.yaml", ci_roots()) == workspace.resolve() / "helm" / "values.yaml"


def test_path_inside_runner_temp_is_accepted(ci_dirs):
    _, runner_temp = ci_dirs

    assert confined_path(str(runner_temp / "report.json"), ci_roots()).parent == runner_temp.resolve()


@pytest.mark.parametrize("raw_path", ["../outside.txt", "helm/../../outside.txt"])
def test_traversal_out_of_the_checkout_is_rejected(ci_dirs, raw_path):
    with pytest.raises(ValueError, match="outside the allowed CI directories"):
        confined_path(raw_path, ci_roots())


def test_absolute_path_outside_the_roots_is_rejected(ci_dirs, tmp_path):
    with pytest.raises(ValueError):
        confined_path(str(tmp_path / "elsewhere" / "file.txt"), ci_roots())


def test_sibling_directory_sharing_the_root_prefix_is_rejected(ci_dirs, tmp_path):
    # A plain string prefix check would wrongly accept "workspace-evil" for "workspace".
    with pytest.raises(ValueError):
        confined_path(str(tmp_path / "workspace-evil" / "file.txt"), ci_roots())


def test_symbolic_link_escaping_the_checkout_is_rejected(ci_dirs, tmp_path):
    workspace, _ = ci_dirs
    outside = tmp_path / "secret.txt"
    outside.write_text("not for CI", encoding="utf-8")
    try:
        os.symlink(outside, workspace / "link.txt")
    except OSError:
        pytest.skip("Creating symbolic links is not permitted on this system")

    with pytest.raises(ValueError):
        confined_path("link.txt", ci_roots())


def test_relative_root_never_matches_an_absolute_candidate(ci_dirs):
    with pytest.raises(ValueError):
        confined_path("file.txt", ["relative-root"])


def test_roots_default_to_the_current_directory_without_runner_variables(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_WORKSPACE", raising=False)
    monkeypatch.delenv("RUNNER_TEMP", raising=False)
    monkeypatch.chdir(tmp_path)

    assert workspace_root() == os.path.realpath(tmp_path)
    assert ci_roots() == [os.path.realpath(tmp_path)]
