"""GitOps promotion: only verified images move forward, idempotently and without force pushes."""

import json
import runpy
import shutil
import subprocess
from types import SimpleNamespace

import pytest

from conftest import SCRIPTS_DIR, load_script

promote = load_script("promote-gitops.py")

REPOSITORY = "ghcr.io/jefer10/sensor-service"
DIGEST = "sha256:" + "ab" * 32
OTHER_DIGEST = "sha256:" + "cd" * 32
CHART = SCRIPTS_DIR.parents[1] / "helm" / "sensor-service"


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def commit_file(repo, name, content, message):
    (repo / name).write_text(content, encoding="utf-8")
    git("add", name, cwd=repo)
    git("commit", "-q", "-m", message, cwd=repo)
    return git("rev-parse", "HEAD", cwd=repo)


@pytest.fixture
def repos(tmp_path, monkeypatch):
    """main history c1 <- c2 <- c3, a bare remote with gitops at c1 and its clone in gitops-branch/."""
    empty_config = tmp_path / "gitconfig"
    empty_config.write_text("", encoding="utf-8")
    for key, value in {
        "GIT_CONFIG_GLOBAL": str(empty_config),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }.items():
        monkeypatch.setenv(key, value)

    source = tmp_path / "source"
    source.mkdir()
    git("init", "-q", "-b", "main", cwd=source)
    shutil.copytree(CHART, source / "helm" / "sensor-service")
    (source / ".gitattributes").write_text("helm/** text eol=lf\n", encoding="utf-8")
    git("add", ".", cwd=source)
    git("commit", "-q", "-m", "c1", cwd=source)
    c1 = git("rev-parse", "HEAD", cwd=source)
    c2 = commit_file(source, "app.txt", "v2\n", "c2")
    c3 = commit_file(source, "app.txt", "v3\n", "c3")

    remote = tmp_path / "remote.git"
    git("init", "-q", "--bare", str(remote), cwd=tmp_path)
    seed = tmp_path / "seed"
    git("clone", "-q", str(source), str(seed), cwd=tmp_path)
    git("checkout", "-q", "-b", "gitops", c1, cwd=seed)
    promote.helm_preview.update_image(REPOSITORY, c1, OTHER_DIGEST, seed / "helm" / "sensor-service" / "values.yaml")
    git("commit", "-q", "-am", "gitops seed", cwd=seed)
    git("push", "-q", str(remote), "gitops", cwd=seed)

    git("clone", "-q", "-b", "gitops", str(remote), "gitops-branch", cwd=source)
    monkeypatch.chdir(source)
    monkeypatch.setattr(promote, "verify_published", lambda request: None)
    monkeypatch.setattr(promote, "validate_chart", lambda request: None)
    return SimpleNamespace(source=source, remote=remote, c1=c1, c2=c2, c3=c3, tmp=tmp_path)


def env_for(commit, **overrides):
    env = {
        "GITOPS_ENABLED": "true",
        "RELEASE_ENABLED": "true",
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_EVENT_NAME": "push",
        "VALIDATE_RESULT": "success",
        "BUILD_RESULT": "success",
        "PUBLISH_RESULT": "success",
        "SONAR_GATE": "success",
        "IMAGE_REPOSITORY": REPOSITORY,
        "EXPECTED_REPOSITORY": REPOSITORY,
        "GITHUB_SHA": commit,
        "IMAGE_DIGEST": DIGEST,
        "GITHUB_RUN_ID": "48205273687",
        "GITHUB_RUN_ATTEMPT": "1",
    }
    env.update(overrides)
    return env


def remote_head(ctx):
    return git("rev-parse", "gitops", cwd=ctx.remote)


def remote_state(ctx):
    return json.loads(git("show", "gitops:deploy/promotion.json", cwd=ctx.remote))


def test_successful_promotion_writes_chart_image_and_evidence(repos, capsys):
    assert promote.main(env_for(repos.c2)) == 0

    state = remote_state(repos)
    assert state["image"] == {"repository": REPOSITORY, "commit": repos.c2, "digest": DIGEST}
    assert state["high_water_mark"] == repos.c2
    assert state["paused"] is False
    assert state["evidence"]["run_url"].endswith("/jefer10/sensor-service/actions/runs/48205273687")
    values = git("show", "gitops:helm/sensor-service/values.yaml", cwd=repos.remote)
    assert f"  tag: {repos.c2}\n  digest: {DIGEST}" in values
    message = git("log", "-1", "--format=%B", "gitops", cwd=repos.remote)
    assert f"Source-Commit: {repos.c2}" in message and f"Image-Digest: {DIGEST}" in message
    changed = git("diff", "--name-only", "gitops~1", "gitops", cwd=repos.remote).split()
    assert changed and all(path.startswith(promote.ALLOWED_PATHS) for path in changed)
    assert "promovida" in capsys.readouterr().out


def test_repeated_execution_is_idempotent(repos, capsys):
    assert promote.main(env_for(repos.c2)) == 0
    head = remote_head(repos)

    assert promote.main(env_for(repos.c2, GITHUB_RUN_ATTEMPT="2")) == 0

    assert remote_head(repos) == head
    assert "ya estaba promovida" in capsys.readouterr().out


def test_an_old_execution_does_not_overwrite_a_newer_promotion(repos, capsys):
    assert promote.main(env_for(repos.c3)) == 0
    head = remote_head(repos)

    assert promote.main(env_for(repos.c2)) == 0

    assert remote_head(repos) == head
    assert remote_state(repos)["image"]["commit"] == repos.c3
    assert "Ejecución antigua" in capsys.readouterr().out


def test_disabled_gitops_skips_before_any_check(repos, monkeypatch, capsys):
    monkeypatch.setattr(promote, "verify_published", lambda request: pytest.fail("must not inspect"))
    head = remote_head(repos)

    assert promote.main(env_for(repos.c2, GITOPS_ENABLED="false")) == 0

    assert remote_head(repos) == head
    assert "GitOps deshabilitado" in capsys.readouterr().out


def test_disabled_release_skips(repos, capsys):
    assert promote.main(env_for(repos.c2, RELEASE_ENABLED="")) == 0
    assert "Publicación deshabilitada" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"SONAR_GATE": "failure"}, "SONAR_GATE no aprobó"),
        ({"VALIDATE_RESULT": "failure"}, "VALIDATE_RESULT no aprobó"),
        ({"BUILD_RESULT": ""}, "BUILD_RESULT no aprobó: sin resultado"),
        ({"PUBLISH_RESULT": "skipped"}, "PUBLISH_RESULT no aprobó"),
        ({"IMAGE_DIGEST": "sha256:abc"}, "Digest inválido"),
        ({"IMAGE_DIGEST": "latest"}, "Digest inválido"),
        ({"IMAGE_REPOSITORY": "ghcr.io/attacker/sensor-service"}, "Repositorio de imagen inesperado"),
        ({"IMAGE_REPOSITORY": "docker.io/jefer10/sensor-service"}, "Repositorio de imagen inesperado"),
        ({"GITHUB_SHA": "59eed72"}, "SHA de commit inválido"),
        ({"GITHUB_RUN_ID": "1; rm -rf"}, "Identificador de ejecución inválido"),
        ({"GITHUB_REF": "refs/heads/feature"}, "Solo se promueven ejecuciones de main"),
        ({"GITHUB_EVENT_NAME": "pull_request"}, "Solo se promueven ejecuciones de main"),
    ],
)
def test_untrusted_or_unapproved_inputs_are_rejected(repos, capsys, overrides, message):
    head = remote_head(repos)

    assert promote.main(env_for(repos.c2, **overrides)) == 1

    assert remote_head(repos) == head
    assert message in capsys.readouterr().out


def test_a_commit_that_diverges_from_the_last_promotion_is_rejected(repos, capsys):
    assert promote.main(env_for(repos.c2)) == 0
    git("checkout", "-q", "-b", "side", repos.c1, cwd=repos.source)
    side = commit_file(repos.source, "side.txt", "x\n", "side")

    assert promote.main(env_for(side)) == 1
    assert "no desciende de la última promoción" in capsys.readouterr().out


def test_an_unknown_sha_is_rejected(repos, capsys):
    assert promote.main(env_for("f" * 40)) == 1
    assert "Commit desconocido" in capsys.readouterr().out


def test_same_commit_with_another_digest_is_rejected(repos, capsys):
    assert promote.main(env_for(repos.c2)) == 0

    assert promote.main(env_for(repos.c2, IMAGE_DIGEST=OTHER_DIGEST)) == 1
    assert "otro digest" in capsys.readouterr().out


def test_a_paused_gitops_branch_is_not_overwritten(repos, capsys):
    assert promote.main(env_for(repos.c2)) == 0
    state_path = repos.source / "gitops-branch" / promote.STATE_FILE
    state = json.loads(state_path.read_text(encoding="utf-8"))
    state.update(paused=True, mode="rollback", reason="rollback de prueba")
    state_path.write_text(json.dumps(state), encoding="utf-8")
    git("commit", "-q", "-am", "pause", cwd=repos.source / "gitops-branch")
    git("push", "-q", "origin", "HEAD:gitops", cwd=repos.source / "gitops-branch")
    head = remote_head(repos)

    assert promote.main(env_for(repos.c3)) == 0

    assert remote_head(repos) == head
    assert "suspendidas en gitops: rollback de prueba" in capsys.readouterr().out


def test_after_resuming_the_same_run_returns_to_the_desired_version(repos):
    assert promote.main(env_for(repos.c3)) == 0
    worktree = repos.source / "gitops-branch"
    git("revert", "--no-edit", "HEAD", cwd=worktree)
    git("push", "-q", "origin", "HEAD:gitops", cwd=worktree)
    assert "deploy/promotion.json" not in git("ls-tree", "-r", "--name-only", "gitops", cwd=repos.remote)

    assert promote.main(env_for(repos.c3, GITHUB_RUN_ATTEMPT="2")) == 0

    assert remote_state(repos)["image"]["commit"] == repos.c3


def test_a_concurrent_update_is_retried_on_top_of_the_new_state(repos, monkeypatch):
    original_push = promote.push_branch
    calls = []

    def push_after_someone_else():
        if not calls:
            other = repos.tmp / "other"
            git("clone", "-q", "-b", "gitops", str(repos.remote), str(other), cwd=repos.tmp)
            commit_file(other, "NOTE.md", "manual\n", "nota manual")
            git("push", "-q", "origin", "gitops", cwd=other)
        calls.append(1)
        return original_push()

    monkeypatch.setattr(promote, "push_branch", push_after_someone_else)

    assert promote.main(env_for(repos.c2)) == 0

    assert len(calls) == 2
    log = git("log", "--format=%s", "gitops", cwd=repos.remote).splitlines()
    assert log[0].startswith("chore(gitops): promueve") and log[1] == "nota manual"
    assert git("rev-list", "--merges", "--count", "gitops", cwd=repos.remote) == "0"


def test_a_conflict_on_every_attempt_fails_without_forcing(repos, monkeypatch, capsys):
    monkeypatch.setattr(promote, "push_branch", lambda: False)
    head = remote_head(repos)

    assert promote.main(env_for(repos.c2)) == 1

    assert remote_head(repos) == head
    assert f"durante {promote.MAX_ATTEMPTS} intentos" in capsys.readouterr().out


def test_files_outside_the_authorized_paths_block_the_commit(repos, capsys):
    (repos.source / "gitops-branch" / "stray.txt").write_text("x", encoding="utf-8")

    assert promote.main(env_for(repos.c2)) == 1
    assert "fuera de las rutas autorizadas" in capsys.readouterr().out


def test_gitops_without_an_image_commit_is_rejected(repos, capsys):
    values = repos.source / "gitops-branch" / "helm" / "sensor-service" / "values.yaml"
    values.write_text("replicaCount: 1\n", encoding="utf-8")

    assert promote.main(env_for(repos.c2)) == 1
    assert "no declara el commit" in capsys.readouterr().out


def test_nothing_to_commit_is_reported_as_noop(repos, monkeypatch):
    monkeypatch.setattr(promote, "commit_changes", lambda request: False)
    assert promote.promote(promote.read_request(env_for(repos.c2)), "2026-12-09T00:00:00+00:00") == "noop"


def completed(returncode=0, stdout=""):
    return subprocess.CompletedProcess([], returncode, stdout=stdout, stderr="boom")


def request_for(commit="a" * 40):
    return promote.read_request(env_for(commit))


def test_an_image_missing_from_the_registry_is_rejected(monkeypatch):
    monkeypatch.setattr(promote, "run", lambda args, cwd=None, check=True: completed(1))
    with pytest.raises(promote.PromotionError, match="no está publicada"):
        promote.verify_published(request_for())


def test_a_published_image_from_another_commit_is_rejected(monkeypatch):
    labels = json.dumps({"org.opencontainers.image.revision": "b" * 40})
    monkeypatch.setattr(promote, "run", lambda args, cwd=None, check=True: completed(0, labels))
    with pytest.raises(promote.PromotionError, match="no corresponde al commit"):
        promote.verify_published(request_for())


def test_a_published_image_of_the_commit_is_accepted(monkeypatch):
    seen = []
    labels = json.dumps({"org.opencontainers.image.revision": "a" * 40})

    def fake_run(args, cwd=None, check=True):
        seen.append(args)
        return completed(0, labels)

    monkeypatch.setattr(promote, "run", fake_run)
    promote.verify_published(request_for())
    assert seen[0][:4] == ["docker", "buildx", "imagetools", "inspect"]
    assert seen[0][4] == f"{REPOSITORY}@{DIGEST}"


def test_chart_validation_requires_the_verified_digest(monkeypatch):
    monkeypatch.setattr(promote, "run", lambda args, cwd=None, check=True: completed(0, "image: other"))
    with pytest.raises(promote.PromotionError, match="no usa el digest verificado"):
        promote.validate_chart(request_for())

    rendered = f'image: "{REPOSITORY}@{DIGEST}"'
    monkeypatch.setattr(promote, "run", lambda args, cwd=None, check=True: completed(0, rendered))
    promote.validate_chart(request_for())


def test_a_failing_command_raises_with_its_error(tmp_path):
    with pytest.raises(promote.PromotionError, match="Falló git"):
        promote.run(["git", "rev-parse", "HEAD"], cwd=tmp_path)


def test_the_command_line_reads_the_workflow_environment(monkeypatch, capsys):
    monkeypatch.setenv("GITOPS_ENABLED", "false")
    monkeypatch.setattr("sys.argv", ["promote-gitops.py"])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(SCRIPTS_DIR / "promote-gitops.py"), run_name="__main__")

    assert exit_info.value.code == 0
    assert "GitOps deshabilitado" in capsys.readouterr().out
