#!/usr/bin/env bash
# Start the local HOS development environment:
# Colima/Docker, host PostgreSQL, Redis, API, Celery, Nginx, and frontend.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="${ROOT}/Hospital-Management-API"
FRONTEND="${ROOT}/Hospital-Web-UI/medixpro/medixpro"

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Required command not found: $1" >&2
    exit 1
  }
}

require_file() {
  [[ -f "$1" ]] || {
    echo "Required file not found: $1" >&2
    exit 1
  }
}

docker_ready() {
  docker info >/dev/null 2>&1
}

start_docker() {
  if docker_ready; then
    echo "Docker daemon is already running."
    return 0
  fi

  if command -v colima >/dev/null 2>&1; then
    echo "Starting Colima..."
    colima start
  else
    echo "Docker daemon is not running. Start Colima or Docker Desktop, then rerun." >&2
    exit 1
  fi

  if ! docker_ready; then
    echo "Docker daemon is still not reachable after startup." >&2
    exit 1
  fi
}

postgres_ready() {
  if command -v pg_isready >/dev/null 2>&1; then
    pg_isready -h 127.0.0.1 -p 5432 >/dev/null 2>&1
    return $?
  fi
  python3 - <<'PY'
import socket
sock = socket.socket()
sock.settimeout(2)
try:
    sock.connect(("127.0.0.1", 5432))
except OSError:
    raise SystemExit(1)
finally:
    sock.close()
PY
}

start_postgres() {
  if postgres_ready; then
    echo "Host PostgreSQL is accepting connections on 127.0.0.1:5432."
    return 0
  fi

  echo "Host PostgreSQL is not reachable on 127.0.0.1:5432."
  if command -v brew >/dev/null 2>&1; then
    local service
    for service in postgresql@16 postgresql@17 postgresql; do
      if brew services list 2>/dev/null | awk '{print $1}' | grep -qx "$service"; then
        echo "Trying: brew services start ${service}"
        brew services start "$service" || true
        break
      fi
    done
    local i
    for i in 1 2 3 4 5 6 7 8 9 10; do
      if postgres_ready; then
        echo "Host PostgreSQL is accepting connections on 127.0.0.1:5432."
        return 0
      fi
      sleep 2
    done
  fi

  echo "Start PostgreSQL 16 and confirm database demo5_db is available, then rerun." >&2
  echo "Optional Compose Postgres uses profile compose-db on host port 5433." >&2
  exit 1
}

require_cmd docker
require_cmd git
require_cmd python3
require_file "${BACKEND}/.env.development"
require_file "${FRONTEND}/.env.development"
require_file "${BACKEND}/scripts/deploy-development.sh"
require_file "${FRONTEND}/scripts/deploy-development.sh"

start_docker
start_postgres

echo
echo "Starting backend stack: Redis, API, Celery worker, Celery beat, Nginx"
(
  cd "$BACKEND"
  DETACH=1 ./scripts/deploy-development.sh
)

echo
echo "Starting frontend"
(
  cd "$FRONTEND"
  ./scripts/deploy-development.sh
)

echo
echo "Development environment is up."
echo "Frontend: http://127.0.0.1:3000/"
echo "API:      http://127.0.0.1:8000/"
echo "Health:   http://127.0.0.1:8000/health/"
echo
echo "Redis is started by the backend Compose stack."
echo "RabbitMQ is not used. Celery broker is Redis."
echo "PostgreSQL stays on the host at localhost:5432 / demo5_db."
