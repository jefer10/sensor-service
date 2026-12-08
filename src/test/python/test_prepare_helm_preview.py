"""Helm review patch: only the validated image reference may change."""

import runpy
import shutil

import pytest

from conftest import SCRIPTS_DIR, load_script

helm_preview = load_script("prepare-helm-preview.py")

CHART_VALUES = SCRIPTS_DIR.parents[1] / "helm" / "sensor-service" / "values.yaml"
REPOSITORY = "ghcr.io/jefer10/sensor-service"
COMMIT = "fcdbbfffd2ef22648344869e21eb095e9a96531a"
DIGEST = "sha256:" + "3b" * 32

VALUES = """replicaCount: 1
image:
  repository: ghcr.io/replace-owner/sensor-service
  tag: bootstrap
  digest: ""
postgres:
  image:
    tag: "16"
"""


@pytest.fixture
def values_file(ci_dirs):
    workspace, _ = ci_dirs
    path = workspace / "values.yaml"
    path.write_text(VALUES, encoding="utf-8")
    return path


def test_image_fields_are_replaced_and_the_rest_is_preserved(values_file):
    helm_preview.update_image("values.yaml", REPOSITORY, COMMIT, DIGEST)

    assert values_file.read_text(encoding="utf-8") == VALUES.replace(
        "ghcr.io/replace-owner/sensor-service", REPOSITORY
    ).replace("tag: bootstrap", f"tag: {COMMIT}").replace('digest: ""', f"digest: {DIGEST}")


def test_the_real_chart_values_can_be_patched(ci_dirs):
    workspace, _ = ci_dirs
    shutil.copy(CHART_VALUES, workspace / "values.yaml")

    helm_preview.update_image("values.yaml", REPOSITORY, COMMIT, DIGEST)

    patched = (workspace / "values.yaml").read_text(encoding="utf-8")
    assert f"  repository: {REPOSITORY}\n  tag: {COMMIT}\n  digest: {DIGEST}\n" in patched


def test_the_file_is_written_with_unix_line_endings(values_file):
    helm_preview.update_image("values.yaml", REPOSITORY, COMMIT, DIGEST)

    assert b"\r\n" not in values_file.read_bytes()


@pytest.mark.parametrize(
    ("repository", "commit", "digest", "message"),
    [
        ("docker.io/jefer10/sensor-service", COMMIT, DIGEST, "Invalid GHCR repository"),
        ("ghcr.io/Jefer10/sensor-service", COMMIT, DIGEST, "Invalid GHCR repository"),
        ("ghcr.io/jefer10/sensor-service\nreplicaCount: 9", COMMIT, DIGEST, "Invalid GHCR repository"),
        (REPOSITORY, COMMIT[:7], DIGEST, "Invalid image revision or digest"),
        (REPOSITORY, COMMIT, "sha256:abc", "Invalid image revision or digest"),
        (REPOSITORY, COMMIT, "latest", "Invalid image revision or digest"),
    ],
)
def test_untrusted_image_data_is_rejected_without_touching_the_file(values_file, repository, commit, digest, message):
    with pytest.raises(ValueError, match=message):
        helm_preview.update_image("values.yaml", repository, commit, digest)

    assert values_file.read_text(encoding="utf-8") == VALUES


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("replicaCount: 1\n", "Missing Helm image values"),
        ("image:\n  repository: a\n  tag: b\n", "Expected one Helm image.digest field"),
        ("image:\n  repository: a\n  tag: b\n  tag: c\n  digest: d\n", "Expected one Helm image.tag field"),
    ],
)
def test_unexpected_values_layout_is_rejected(ci_dirs, content, message):
    workspace, _ = ci_dirs
    (workspace / "values.yaml").write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        helm_preview.update_image("values.yaml", REPOSITORY, COMMIT, DIGEST)


def test_values_file_must_belong_to_the_checkout_even_inside_runner_temp(ci_dirs):
    _, runner_temp = ci_dirs
    foreign = runner_temp / "values.yaml"
    foreign.write_text(VALUES, encoding="utf-8")

    with pytest.raises(ValueError, match="outside the allowed CI directories"):
        helm_preview.update_image(str(foreign), REPOSITORY, COMMIT, DIGEST)
    assert foreign.read_text(encoding="utf-8") == VALUES


def test_command_line_reads_the_image_from_the_workflow_environment(values_file, monkeypatch):
    monkeypatch.setenv("IMAGE_REPOSITORY", REPOSITORY)
    monkeypatch.setenv("GITHUB_SHA", COMMIT)
    monkeypatch.setenv("IMAGE_DIGEST", DIGEST)
    monkeypatch.setattr("sys.argv", ["prepare-helm-preview.py", "values.yaml"])

    runpy.run_path(str(SCRIPTS_DIR / "prepare-helm-preview.py"), run_name="__main__")

    assert f"digest: {DIGEST}" in values_file.read_text(encoding="utf-8")
