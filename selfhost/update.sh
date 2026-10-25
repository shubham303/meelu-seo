#!/bin/sh
set -e
cd "$(dirname "$0")"
git pull --ff-only
docker compose -f docker-compose.yml -f caddy.yml up -d --build --remove-orphans
docker image prune -f
