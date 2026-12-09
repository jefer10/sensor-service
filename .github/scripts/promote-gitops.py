"""Promote the image approved by CI to the gitops branch (ADR-006, Etapa 4).

Run it from the root of the checkout of the commit that passed CI, with full history, and
with the gitops branch checked out in gitops-branch/. Every path is a constant: the workflow
inputs only decide what is written inside the files, and they are validated first.

The promotion copies the approved chart, writes the verified image reference and records the
evidence in deploy/promotion.json. It refuses commits older than the last promotion, it does
nothing when the image is already promoted, it honours a pause flag set by a rollback, and it
never force-pushes: if gitops moves while it works, it starts again from the new state.
"""

import importlib.util
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

SOURCE_CHART = Path("helm/sensor-service")
SOURCE_ATTRIBUTES = Path(".gitattributes")
WORKTREE = Path("gitops-branch")
CHART_DIR = "helm/sensor-service"
STATE_FILE = "deploy/promotion.json"
ALLOWED_PATHS = (CHART_DIR + "/", ".gitattributes", STATE_FILE)
BRANCH = "gitops"
MAX_ATTEMPTS = 3
GATES = ("VALIDATE_RESULT", "BUILD_RESULT", "PUBLISH_RESULT", "SONAR_GATE")
BOT_NAME = "github-actions[bot]"
BOT_EMAIL = "41898282+github-actions[bot]@users.noreply.github.com"

SHA = re.compile(r"[0-9a-f]{40}")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
REPOSITORY = re.compile(r"ghcr\.io/[a-z0-9._-]+/[a-z0-9._-]+")
RUN_ID = re.compile(r"[0-9]{1,20}")
VALUES_TAG = re.compile(r"(?m)^image:\n(?:^  .*\n)*?^  tag: ([0-9a-f]{40})$")


class Skip(Exception):
    """The promotion must not happen, and that is not an error (disabled, paused, stale)."""


class PromotionError(Exception):
    """The promotion is unsafe or failed: the job must fail."""


def _load_helm_preview():
    path = Path(__file__).with_name("prepare-helm-preview.py")
    spec = importlib.util.spec_from_file_location("prepare_helm_preview", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


helm_preview = _load_helm_preview()


def read_request(env) -> dict:
    """Validate the workflow context and return the image to promote."""
    if env.get("GITOPS_ENABLED") != "true":
        raise Skip("GitOps deshabilitado (GITOPS_ENABLED distinto de true)")
    if env.get("RELEASE_ENABLED") != "true":
        raise Skip("Publicación deshabilitada (RELEASE_ENABLED distinto de true)")
    if env.get("GITHUB_REF") != "refs/heads/main" or env.get("GITHUB_EVENT_NAME") == "pull_request":
        raise PromotionError("Solo se promueven ejecuciones de main")
    for gate in GATES:
        if env.get(gate) != "success":
            raise PromotionError(f"{gate} no aprobó: {env.get(gate) or 'sin resultado'}")
    repository = env.get("IMAGE_REPOSITORY", "")
    if not REPOSITORY.fullmatch(repository) or repository != env.get("EXPECTED_REPOSITORY"):
        raise PromotionError("Repositorio de imagen inesperado")
    commit, digest = env.get("GITHUB_SHA", ""), env.get("IMAGE_DIGEST", "")
    if not SHA.fullmatch(commit):
        raise PromotionError("SHA de commit inválido")
    if not DIGEST.fullmatch(digest):
        raise PromotionError("Digest inválido")
    run_id, attempt = env.get("GITHUB_RUN_ID", ""), env.get("GITHUB_RUN_ATTEMPT", "")
    if not RUN_ID.fullmatch(run_id) or not RUN_ID.fullmatch(attempt):
        raise PromotionError("Identificador de ejecución inválido")
    return {
        "repository": repository,
        "commit": commit,
        "digest": digest,
        "run_id": run_id,
        "run_attempt": attempt,
        "run_url": f"https://github.com/{repository.removeprefix('ghcr.io/')}/actions/runs/{run_id}",
    }


def run(args, cwd=None, check=True) -> subprocess.CompletedProcess:
    """Run a fixed command. Arguments are lists: no shell is involved."""
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)
    if check and result.returncode != 0:
        raise PromotionError(f"Falló {' '.join(args[:3])}: {result.stderr.strip()[:300]}")
    return result


def verify_published(request: dict) -> None:
    """The digest must exist in GHCR and carry the revision label of the commit."""
    reference = f"{request['repository']}@{request['digest']}"
    result = run(
        ["docker", "buildx", "imagetools", "inspect", reference, "--format", "{{json .Image.Config.Labels}}"],
        check=False,
    )
    if result.returncode != 0:
        raise PromotionError("La imagen no está publicada en GHCR")
    labels = json.loads(result.stdout or "{}")
    if labels.get("org.opencontainers.image.revision") != request["commit"]:
        raise PromotionError("La imagen publicada no corresponde al commit")


def is_ancestor(older: str, newer: str) -> bool:
    """True when older is in the history of newer, using the source checkout."""
    result = run(["git", "merge-base", "--is-ancestor", older, newer], check=False)
    if result.returncode not in (0, 1):
        raise PromotionError(f"Commit desconocido en el historial de main: {older[:12]}")
    return result.returncode == 0


def read_state():
    path = WORKTREE / STATE_FILE
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def deployed_commit() -> str:
    """Commit of the image in the gitops values, used before the first recorded promotion."""
    match = VALUES_TAG.search((WORKTREE / CHART_DIR / "values.yaml").read_text(encoding="utf-8"))
    if not match:
        raise PromotionError("gitops no declara el commit de la imagen")
    return match.group(1)


def decide(request: dict, state) -> str:
    """Return promote, noop or raise Skip/PromotionError, without touching any file."""
    if state and state.get("paused"):
        raise Skip(f"Promociones suspendidas en gitops: {state.get('reason', 'sin motivo')}")
    current = (state or {}).get("image", {})
    if current.get("commit") == request["commit"]:
        if current.get("digest") != request["digest"]:
            raise PromotionError("gitops ya tiene este commit con otro digest")
        return "noop"
    high_water_mark = (state or {}).get("high_water_mark") or deployed_commit()
    if high_water_mark != request["commit"] and not is_ancestor(high_water_mark, request["commit"]):
        if is_ancestor(request["commit"], high_water_mark):
            raise Skip(f"Ejecución antigua: gitops ya promovió {high_water_mark[:12]}, posterior a este commit")
        raise PromotionError("El commit no desciende de la última promoción")
    return "promote"


def apply(request: dict, promoted_at: str) -> None:
    """Copy the approved chart, set the image and record the promotion."""
    target_chart = WORKTREE / CHART_DIR
    shutil.rmtree(target_chart, ignore_errors=True)
    shutil.copytree(SOURCE_CHART, target_chart)
    shutil.copyfile(SOURCE_ATTRIBUTES, WORKTREE / ".gitattributes")
    helm_preview.update_image(request["repository"], request["commit"], request["digest"], target_chart / "values.yaml")
    state = {
        "schema": 1,
        "paused": False,
        "mode": "promotion",
        "image": {"repository": request["repository"], "commit": request["commit"], "digest": request["digest"]},
        "high_water_mark": request["commit"],
        "evidence": {
            "run_id": request["run_id"],
            "run_attempt": request["run_attempt"],
            "run_url": request["run_url"],
            "artifacts": [f"quality-{request['commit']}", f"trivy-image-{request['commit']}"],
        },
        "promoted_at": promoted_at,
    }
    state_path = WORKTREE / STATE_FILE
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8", newline="\n")


def validate_chart(request: dict) -> None:
    """Lint and render the promoted chart; the render must use the verified digest."""
    chart = str(WORKTREE / CHART_DIR)
    run(["helm", "lint", chart, "-f", f"{chart}/values-dev.yaml"])
    rendered = run(["helm", "template", "sensor-service", chart, "-n", "dev", "-f", f"{chart}/values-dev.yaml"]).stdout
    if f"{request['repository']}@{request['digest']}" not in rendered:
        raise PromotionError("El chart renderizado no usa el digest verificado")


def commit_changes(request: dict) -> bool:
    """Stage only the authorized paths and commit. False when nothing changed."""
    run(["git", "add", "-A", "--", CHART_DIR, ".gitattributes", STATE_FILE], cwd=WORKTREE)
    staged = run(["git", "diff", "--cached", "--name-only"], cwd=WORKTREE).stdout.split()
    if not staged:
        return False
    unexpected = [path for path in staged if not path.startswith(ALLOWED_PATHS)]
    pending = run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=WORKTREE).stdout.splitlines()
    unstaged = [line for line in pending if not line.startswith(("M  ", "A  ", "D  ", "R  "))]
    if unexpected or unstaged:
        raise PromotionError(f"Cambios fuera de las rutas autorizadas: {unexpected or unstaged}")
    message = (
        f"chore(gitops): promueve sensor-service {request['commit'][:7]} a dev\n\n"
        f"Imagen {request['repository']}@{request['digest']} aprobada por CI.\n\n"
        f"Source-Commit: {request['commit']}\n"
        f"Image-Digest: {request['digest']}\n"
        f"Run: {request['run_url']} (intento {request['run_attempt']})\n"
        f"Evidence: quality-{request['commit']}, trivy-image-{request['commit']}\n"
    )
    run(["git", "-c", f"user.name={BOT_NAME}", "-c", f"user.email={BOT_EMAIL}", "commit", "-q", "-m", message], cwd=WORKTREE)
    return True


def push_branch() -> bool:
    """Fast-forward push. False when gitops moved (rejected), never forced."""
    return run(["git", "push", "origin", f"HEAD:refs/heads/{BRANCH}"], cwd=WORKTREE, check=False).returncode == 0


def refresh_worktree() -> None:
    run(["git", "fetch", "-q", "origin", BRANCH], cwd=WORKTREE)
    run(["git", "reset", "-q", "--hard", f"origin/{BRANCH}"], cwd=WORKTREE)


def promote(request: dict, promoted_at: str) -> str:
    for _ in range(MAX_ATTEMPTS):
        if decide(request, read_state()) == "noop":
            return "noop"
        apply(request, promoted_at)
        validate_chart(request)
        if not commit_changes(request):
            return "noop"
        if push_branch():
            return "promoted"
        refresh_worktree()
    raise PromotionError(f"gitops cambió durante {MAX_ATTEMPTS} intentos; reintentar la ejecución")


def main(env=None) -> int:
    env = os.environ if env is None else env
    try:
        request = read_request(env)
        verify_published(request)
        outcome = promote(request, datetime.now(timezone.utc).isoformat(timespec="seconds"))
    except Skip as reason:
        print(f"## GitOps\n\nPromoción omitida: {reason}.")
        return 0
    except PromotionError as error:
        print(f"## GitOps\n\nPromoción rechazada: {error}.")
        return 1
    head = run(["git", "rev-parse", "HEAD"], cwd=WORKTREE).stdout.strip()
    verb = "promovida" if outcome == "promoted" else "ya estaba promovida (sin cambios)"
    print(
        f"## GitOps\n\nImagen `{request['repository']}@{request['digest']}` {verb}.\n\n"
        f"- Commit de origen: `{request['commit']}`\n- Revisión de `{BRANCH}`: `{head}`\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
