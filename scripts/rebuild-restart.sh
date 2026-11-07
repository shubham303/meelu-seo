#!/usr/bin/env bash

set -euo pipefail

export BUILDX_NO_DEFAULT_ATTESTATIONS=1

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if [[ -f .env ]]; then
  while IFS='=' read -r name _; do
    unset "$name"
  done < <(grep -E '^[A-Za-z_][A-Za-z0-9_]*=' .env)
fi

BUILD_ARGS=()
RESTART_ALL=false
for arg in "$@"; do
  case "$arg" in
    --no-cache) BUILD_ARGS=(--no-cache) ;;
    --all) RESTART_ALL=true ;;
    *)
      echo "Usage: scripts/rebuild-restart.sh [--all] [--no-cache]" >&2
      exit 2
      ;;
  esac
done

wait_for() {
  local name="$1" service="$2" port="$3" path="$4"
  local url="http://$(docker compose port "$service" "$port")${path}"
  for _ in $(seq 1 90); do
    if curl -fsS --max-time 2 -o /dev/null "$url" 2>/dev/null; then
      echo "==> ${name} up at ${url}"
      return 0
    fi
    sleep 1
  done
  echo "!! ${name} did not come up on ${url}. Check: docker compose logs ${service}" >&2
  return 1
}

echo "==> Building images"
docker compose build ${BUILD_ARGS[@]+"${BUILD_ARGS[@]}"}

if [[ "$RESTART_ALL" == true ]]; then
  echo "==> Stopping containers"
  docker compose down --remove-orphans
fi

echo "==> Starting containers (only changed ones restart unless --all)"
docker compose up -d --remove-orphans

wait_for "API" api 8000 /healthz
wait_for "Agent server" agent 8484 /health
wait_for "Agent runner" agent-runner 8585 /health
wait_for "Dashboard" dashboard 3000 /login

echo "==> Container status"
docker compose ps

echo "==> Meelu is running at http://$(docker compose port dashboard 3000)"
