"""Update the chart image fields in the local checkout to render a review patch."""

import os
import re
import sys
from pathlib import Path


def update_image(values_path: Path, repository: str, commit: str, digest: str) -> None:
    if not re.fullmatch(r"ghcr\.io/[a-z0-9._-]+/[a-z0-9._-]+", repository):
        raise ValueError("Invalid GHCR repository")
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("Invalid image revision or digest")

    values = values_path.read_text(encoding="utf-8")
    image = re.search(r"(?m)^image:\n(?:^  [^\n]+\n)+", values)
    if not image:
        raise ValueError("Missing Helm image values")
    updated = image.group()
    for key, value in {"repository": repository, "tag": commit, "digest": digest}.items():
        updated, replacements = re.subn(rf"(?m)^  {key}: .+$", f"  {key}: {value}", updated)
        if replacements != 1:
            raise ValueError(f"Expected one Helm image.{key} field")
    values_path.write_text(values[:image.start()] + updated + values[image.end():], encoding="utf-8", newline="\n")


if __name__ == "__main__":
    update_image(Path(sys.argv[1]), os.environ["IMAGE_REPOSITORY"], os.environ["GITHUB_SHA"], os.environ["IMAGE_DIGEST"])
