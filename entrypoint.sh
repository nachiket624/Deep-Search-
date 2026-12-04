#!/usr/bin/env bash
set -euo pipefail

DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-3306}"
APP_MODE="${APP_MODE:-gui}"

# Ensure runtime directories are writable
mkdir -p "${INDEX_DIR:-/app/indexfiles}" "${LOG_DIR:-/app/logs}" /data
chmod -R u+rwX,go+rwX "${INDEX_DIR:-/app/indexfiles}" "${LOG_DIR:-/app/logs}" || true

echo "[DeepSearch] Waiting for MySQL at ${DB_HOST}:${DB_PORT}..."
for i in $(seq 1 60); do
    if nc -z "${DB_HOST}" "${DB_PORT}" 2>/dev/null; then
        echo "[DeepSearch] MySQL is reachable."
        break
    fi
    sleep 1
done

cd /app/DeepSearch

# Initialize database schema if needed
python -c "from dbconnection.db_utils import create_database_if_not_exists, create_table; create_database_if_not_exists(); create_table()" || true

if [ "${APP_MODE}" = "monitor" ]; then
    echo "[DeepSearch] Starting file monitor on WATCH_DIRS=${WATCH_DIRS:-/data}..."
    exec python services/filemonitor.py
elif [ "${APP_MODE}" = "index" ]; then
    echo "[DeepSearch] Running one-shot indexer on WATCH_DIRS=${WATCH_DIRS:-/data}..."
    exec python services/indexall.py
else
    if [ -n "${DISPLAY:-}" ] && [ -S /tmp/.X11-unix/X0 ] 2>/dev/null; then
        echo "[DeepSearch] Using host X11 DISPLAY=${DISPLAY}"
        exec python main.py
    else
        echo "[DeepSearch] Starting virtual display + noVNC on http://localhost:6080 ..."
        export DISPLAY=:99
        Xvfb :99 -screen 0 1366x800x24 -ac +extension GLX +render -noreset &
        sleep 1
        fluxbox &
        x11vnc -display :99 -forever -shared -nopw -rfbport 5900 -quiet &
        websockify --web=/usr/share/novnc/ 6080 localhost:5900 &
        exec python main.py
    fi
fi
