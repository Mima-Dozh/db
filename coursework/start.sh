#!/usr/bin/env bash
set -euo pipefail

# Запуск работает из любой директории.
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

if ! command -v docker >/dev/null 2>&1; then
    echo "Не найден Docker. Установите Docker с поддержкой Compose." >&2
    exit 1
fi

if ! docker compose version >/dev/null 2>&1; then
    echo "Не найден Docker Compose. Установите плагин Compose." >&2
    exit 1
fi

if ! docker info >/dev/null 2>&1; then
    echo "Docker не запущен. Запустите Docker Desktop или службу Docker и повторите команду." >&2
    exit 1
fi

if [[ ! -e .env ]]; then
    if ! command -v python3 >/dev/null 2>&1; then
        echo "Для первого запуска нужен Python 3: он создаёт .env со случайными паролями." >&2
        exit 1
    fi
    python3 scripts/configure.py
fi

echo "Собираем и запускаем приложение…"
if ! docker compose up --build --detach --wait --wait-timeout 120; then
    echo "Не удалось запустить приложение. Проверьте состояние: docker compose ps -a" >&2
    exit 1
fi

echo "Приложение готово: http://localhost:8000"
echo "Swagger: http://localhost:8000/swagger"
