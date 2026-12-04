# Changelog & Shared Project Context

This document records all changes, architectural decisions, environment contracts, and conventions for **Deep Search** so context is preserved and shared across multiple AI models and contributors.

---

## [2026-12-04] Dockerization, Cross-Platform Fixes & Modern UI

### 1. Codebase Fixes & Cross-Platform Compatibility
- **`DeepSearch/main.py`**:
  - Resolved three unresolved Git merge conflict blocks (`HEAD` vs `5e259c9d`), preserving Fernet credential encryption, `post_ui_load()`, and Windows `AppUserModelID` guarded by `try/except ImportError`.
  - Replaced hardcoded `DB_HOST`, `DB_NAME`, `LOG_FILE`, and `./assets/icon.png` with environment-aware and `os.path.join(basedir, ...)` paths.
  - Added `or []` fallback on `fetch_all_files()` in `post_ui_load()` to prevent `TypeError` when the database is empty or unreachable on first boot.
  - Added environment-variable credential bypass in `load_credentials()` when `DB_USER` and `DB_PASSWORD` are set.
- **`DeepSearch/dbconnection/db_utils.py`**:
  - Added environment variable support: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DEEPSEARCH_CONFIG_FILE`, `DEEPSEARCH_KEY_FILE`, and `LOG_DIR`.
  - Fixed `LOG_DIR` crash on Linux/Docker where `APPDATA` is unset (now falls back to `~/.local/share/NexaTech/Deep Search`).
  - Standardized `CONFIG_FILE` and `KEY_FILE` to `~/.myapp_config.json` and `~/.myapp_key.key`.
- **`DeepSearch/core/{indextxt,indexpdf,indexdoc}.py` & `DeepSearch/search/{searchtxt,searchpdf,searchdocx}.py`**:
  - Replaced Windows-only relative backslash paths (`..\indexfiles\...`) with `os.path.join(os.getenv("INDEX_DIR", ...), ...)` so indexers and searchers resolve identical paths on both Linux and Windows.
  - Normalized `get_excluded_dirs()` paths for cross-platform safety.
- **`DeepSearch/services/{filemonitor,indexall}.py`**:
  - Added `WATCH_DIRS` environment variable support (defaults to `/data` on Linux/Docker or `C:/` on Windows for `indexall.py`, and `psutil` fixed partitions when `WATCH_DIRS` is unset in `filemonitor.py`).
  - Updated `LOG_FILE` in `filemonitor.py` to honor `LOG_DIR`.

### 2. Modern UI Upgrade
- **`DeepSearch/app/modern_theme.py`** *(new)*:
  - Added `DARK_QSS` (default slate/indigo palette: `#0f172a` background, `#1e293b` elevated surfaces, `#6366f1` primary accent) and `LIGHT_QSS`, exposed via `apply_modern_theme(app, theme)`.
- **`DeepSearch/main.py`**:
  - Added `setup_modern_ui()` for search bar placeholder, leading search icon, clear button, alternating table rows, `QHeaderView.Stretch` on the Path column, `38px` row height, and clean status bar (`processlabel`).
  - Wired `File -> Toggle Theme (Dark/Light)` (`actionTheam`) to `toggle_theme()` for live dark/light switching.

### 3. Dockerization & Permissions
- **`Dockerfile`**, **`docker-compose.yml`**, **`entrypoint.sh`**, **`.dockerignore`**, **`.env.example`**, **`DeepSearch/requirements-docker.txt`**:
  - Multi-service Compose stack: `db` (`mysql:8.0` with healthcheck & `mysql_data` volume), `app` (PySide6 GUI via host X11 or built-in `Xvfb` + `fluxbox` + `x11vnc` + `noVNC` on port `6080`), and `monitor` (`services/filemonitor.py`).
  - Linux-compatible `requirements-docker.txt` (excludes Windows-only `pywin32`, `pywin32-ctypes`, `pefile`; includes `cryptography` and `psutil`).
  - Permissions configured: `chmod +x /app/entrypoint.sh`, `chmod -R 777 /app/indexfiles /app/logs /data`, `shm_size: 512m`, `QT_X11_NO_MITSHM=1`, `cap_add: [DAC_READ_SEARCH]`, `security_opt: [seccomp:unconfined]`, and `:rw` bind mount for `${HOST_DATA_DIR:-./data}:/data`.

---

## Shared Architecture & Context for Future Models

| Component | Entry Point / File | Purpose |
| :--- | :--- | :--- |
| Desktop GUI | `DeepSearch/main.py` | PySide6 main window, search, settings, theme toggle |
| UI Theme | `DeepSearch/app/modern_theme.py` | `DARK_QSS`, `LIGHT_QSS`, `apply_modern_theme()` |
| Dialogs | `DeepSearch/app/loaddialogs.py` | Advanced search & full-text Whoosh result dialogs |
| DB Utilities | `DeepSearch/dbconnection/db_utils.py` | MySQL connection, `files` schema, Fernet/env credentials |
| Whoosh Indexers | `DeepSearch/core/index{txt,pdf,doc}.py` | Build/update Whoosh full-text indexes |
| Whoosh Search | `DeepSearch/search/search{txt,pdf,docx}.py` | Query Whoosh indexes & verify against MySQL |
| File Monitor | `DeepSearch/services/filemonitor.py` | Cross-platform `watchdog` service (used in Docker `monitor`) |
| Full Scanner | `DeepSearch/services/indexall.py` | One-shot directory scanner into MySQL `files` table |
| Windows Service | `DeepSearch/services/DeepSearchService.py` | Windows-only `win32serviceutil` wrapper (not used in Linux Docker) |

### Environment Variables
- `DB_HOST` (default `localhost`, Compose `db`)
- `DB_PORT` (default `3306`)
- `DB_NAME` (default `dbdeepsearch`)
- `DB_USER`, `DB_PASSWORD` (if set, bypasses encrypted `~/.myapp_config.json`)
- `INDEX_DIR` (default `DeepSearch/indexfiles`, Docker `/app/indexfiles`)
- `LOG_DIR` (default OS appdata/home, Docker `/app/logs`)
- `WATCH_DIRS` (directory to watch/index, Docker `/data`)
- `APP_MODE` (`gui` | `monitor` | `index`)
