#!/usr/bin/env bash
set -euo pipefail

APP_MODE="${APP_MODE:-gui}"
DB_DIR="$(dirname "${DEEPSEARCH_DB_PATH:-/app/db/deepsearch.db}")"

# Ensure runtime directories are writable
mkdir -p "${DB_DIR}" "${INDEX_DIR:-/app/indexfiles}" "${LOG_DIR:-/app/logs}" /data
chmod -R u+rwX,go+rwX "${DB_DIR}" "${INDEX_DIR:-/app/indexfiles}" "${LOG_DIR:-/app/logs}" || true

cd /app/DeepSearch

# Initialize SQLite database schema & indexes
python -c "from dbconnection.db_utils import create_table; create_table()"

if [ "${APP_MODE}" = "monitor" ]; then
    echo "[DeepSearch] Starting file metadata monitor on WATCH_DIRS=${WATCH_DIRS:-/data}..."
    exec python services/filemonitor.py
elif [ "${APP_MODE}" = "index" ]; then
    echo "[DeepSearch] Running one-shot metadata indexer on WATCH_DIRS=${WATCH_DIRS:-/data}..."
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
