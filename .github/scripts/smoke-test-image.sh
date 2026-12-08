#!/usr/bin/env bash
# Functional smoke test of a built image (ADR-019): runs it against an ephemeral
# PostgreSQL, checks the non-root user and the HTTP contract, then removes only the
# containers, network and anonymous volumes this script created.
set -euo pipefail

: "${IMAGE:?Set IMAGE to the image reference to test}"
: "${EXPECTED_COMMIT:?Set EXPECTED_COMMIT to the commit the image must report}"
python_bin="${PYTHON:-python3}"
http_port="${SMOKE_HTTP_PORT:-18080}"
management_port="${SMOKE_MANAGEMENT_PORT:-18081}"
# Same PostgreSQL 16 digest as the Testcontainers integration tests.
postgres_image="postgres@sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

suffix="$(date +%s)-$$"
network="sensor-smoke-$suffix"
db="sensor-smoke-db-$suffix"
app="sensor-smoke-app-$suffix"
# Throwaway credential for this run only; passed through the environment, never as an argument.
POSTGRES_PASSWORD="$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')"
DB_PASSWORD="$POSTGRES_PASSWORD"
export POSTGRES_PASSWORD DB_PASSWORD
if [[ -n "${GITHUB_ACTIONS:-}" ]]; then
  echo "::add-mask::$POSTGRES_PASSWORD"
fi

cleanup() {
  local status=$?
  if (( status != 0 )); then
    echo "Smoke test failed; last application log lines:"
    docker logs --tail 60 "$app" 2>&1 || true
  fi
  docker rm --force --volumes "$app" "$db" >/dev/null 2>&1 || true
  docker network rm "$network" >/dev/null 2>&1 || true
  exit "$status"
}
trap cleanup EXIT

test "$(docker image inspect --format '{{.Config.User}}' "$IMAGE")" = "10001:10001"

docker network create "$network" >/dev/null
docker run --detach --name "$db" --network "$network" \
  -e POSTGRES_DB=sensors -e POSTGRES_USER=sensors -e POSTGRES_PASSWORD \
  "$postgres_image" >/dev/null
for _ in $(seq 1 30); do
  docker exec "$db" pg_isready -U sensors -d sensors >/dev/null 2>&1 && break
  sleep 2
done
docker exec "$db" pg_isready -U sensors -d sensors >/dev/null

docker run --detach --name "$app" --network "$network" \
  -p "127.0.0.1:$http_port:8080" -p "127.0.0.1:$management_port:8081" \
  -e "DB_URL=jdbc:postgresql://$db:5432/sensors" -e DB_USER=sensors -e DB_PASSWORD \
  "$IMAGE" >/dev/null

"$python_bin" "$script_dir/check-running-service.py" \
  --http-port "$http_port" --management-port "$management_port" \
  --expected-commit "$EXPECTED_COMMIT"
