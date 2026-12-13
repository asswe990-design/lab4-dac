#!/usr/bin/env bash
# Запуск проекта в Codespaces. Никогда не завершается с ошибкой, чтобы среда не переходила в recovery mode.
cd "$(dirname "$0")/.."
[ -f .env ] || cp .env.example .env
for i in $(seq 1 60); do
  docker info >/dev/null 2>&1 && break
  sleep 2
done
docker compose up -d --build 2>&1 | tail -n 40 || true
docker compose ps || true
exit 0
