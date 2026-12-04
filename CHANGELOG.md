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
  - Parameterized `build_qss(palette)` + `THEMES` registry supporting 5 themes (`Midnight Indigo (Dark)`, `Light Slate`, `Emerald Forest (Dark)`, `Sunset Amber (Dark)`, `Nordic Frost (Dark)`), exposed via `apply_modern_theme(app, theme_key, qdarktheme_module)` and `get_available_themes()`.
- **`DeepSearch/app/menu_actions.py`** *(new)*:
  - Modular Everything-style menu bar: `File` (New Search Window, Open/Close File List, Export CSV/JSON, Settings, Theme, Exit), `Edit` (Cut/Copy/Paste, Copy/Move to Folder, Select All/Invert, Advanced), `View` (Filters, Preview `Alt+P`, Status Bar, Thumbnail/Details modes, Window Size, Zoom, Sort by, Go To Home, Refresh `F5`, On Top), `Search` (Match Case/Whole Word/Path/Diacritics, Regex, Filters, category radio group), `Bookmarks` (Add/Organize persistent bookmarks), `Tools`, and `Help`.
- **`DeepSearch/main.py`**:
  - Added `setup_modern_ui()`, collapsible `preview_pane`, `EXTENSION_GROUPS` dictionary, and wired `setup_all_menus(self)`.
  - Added `File -> Theme` submenu (`setup_theme_menu_into()`) with exclusive checkable actions and persistence in `~/.myapp_theme.json`.

### 3. Dockerization & Permissions
- **`Dockerfile`**, **`docker-compose.yml`**, **`entrypoint.sh`**, **`.dockerignore`**, **`.env.example`**, **`DeepSearch/requirements-docker.txt`**:
  - Multi-service Compose stack: `db` (`mysql:8.0` with healthcheck & `mysql_data` volume), `app` (PySide6 GUI via host X11 or built-in `Xvfb` + `fluxbox` + `x11vnc` + `noVNC` on port `6080`), and `monitor` (`services/filemonitor.py`).
  - Linux-compatible `requirements-docker.txt` (excludes Windows-only `pywin32`, `pywin32-ctypes`, `pefile`; includes `cryptography` and `psutil`).
  - Permissions configured: `chmod +x /app/entrypoint.sh`, `chmod -R 777 /app/indexfiles /app/logs /data`, `shm_size: 512m`, `QT_X11_NO_MITSHM=1`, `cap_add: [DAC_READ_SEARCH]`, `security_opt: [seccomp:unconfined]`, and `:rw` bind mount for `${HOST_DATA_DIR:-./data}:/data`.

### 4. SQLite Migration (Metadata-Only Storage)
- **`DeepSearch/dbconnection/db_utils.py`**:
  - Migrated from MySQL (`mysql-connector-python`) to built-in **SQLite 3** (`sqlite3`) with `PRAGMA journal_mode=WAL`, `PRAGMA synchronous=NORMAL`, `PRAGMA busy_timeout=5000`, and B-tree indexes (`idx_files_name`, `idx_files_type`, `idx_files_mtime`).
  - Database path is configurable via `DEEPSEARCH_DB_PATH` (defaulting to `~/.local/share/NexaTech/Deep Search/deepsearch.db` or `%APPDATA%\NexaTech\Deep Search\deepsearch.db`, and `/app/db/deepsearch.db` in Docker).
- **`DeepSearch/main.py` & `DeepSearch/app/advancesearch.py`**:
  - Updated all queries to SQLite `?` placeholders (`LOWER(...) LIKE LOWER(?)`, `GLOB` for case-sensitive matches) and removed the mandatory DB credential login screen.
- **`DeepSearch/services/{filemonitor,indexall,DeepSearchService}.py`**:
  - Switched to metadata-only insert/update/delete (`ON CONFLICT(path) DO UPDATE SET ...` and `DELETE FROM files WHERE path = ?`) with an initial scan on `filemonitor.py` startup.
- **`docker-compose.yml`, `entrypoint.sh`, `Dockerfile`, `.env.example`**:
  - Removed the `db` (`mysql:8.0`) container; `app` and `monitor` now share the `db_data:/app/db` volume.

### 5. Live Sync, Folder Monitoring, Spotlight Search & Beta Installer
- **`DeepSearch/app/spotlight.py`** *(new)* & **`DeepSearch/main.py`**:
  - Added `SpotlightDialog` floating search overlay triggered via `Ctrl+Space`, `Ctrl+Alt+Space` (global Windows hotkey + Qt shortcut), or `Search -> Spotlight Search...`.
  - Added 500ms live DB fingerprint sync (`_sync_if_db_changed()`) and numeric `Size` sorting (`Qt.EditRole`).
- **`DeepSearch/services/filemonitor.py`**:
  - Added directory indexing (`type = 'folder'`), recursive delete/move handling, `SKIP_DIR_NAMES` filtering, and `WATCH_POLLING` (`PollingObserver(timeout=0.5)`).
- **`installer/`** *(new)*:
  - Added `DeepSearch-Beta-Setup.bat`, `install_beta.ps1`, `Uninstall-DeepSearch-Beta.bat`, `uninstall_beta.ps1`, and `deepsearch_beta.iss` (`v0.2.0-beta`) with Desktop/Start Menu shortcuts, Windows Uninstall registry entry, and auto-started background monitor.
- **`DeepSearch/app/ux_helpers.py`** *(new)* & **`DeepSearch/app/global_hotkey.py`** *(new)*:
  - Added file-type icons, human-readable sizes (`SizeTableItem` with numeric sort), 200ms debounced live search, double-click open, right-click context menu, empty-state overlay, `RichPreviewPane` (metadata + image thumbnails + text), Watched Folders manager in Settings (`~/.myapp_watch_dirs.json`), system tray background mode, and system-wide `Ctrl + double Spacebar` global hotkey.

---

## Shared Architecture & Context for Future Models

| Component | Entry Point / File | Purpose |
| :--- | :--- | :--- |
| Desktop GUI | `DeepSearch/main.py` | PySide6 main window, search, settings, theme toggle |
| UI Theme | `DeepSearch/app/modern_theme.py` | `DARK_QSS`, `LIGHT_QSS`, `apply_modern_theme()` |
| Dialogs | `DeepSearch/app/loaddialogs.py` | Advanced search & full-text Whoosh result dialogs |
| DB Utilities | `DeepSearch/dbconnection/db_utils.py` | MySQL connection, `files` schema, Fernet/env credentials |
| Whoosh Indexers | `DeepSearch/core/extractors.py`, `DeepSearch/core/index_manager.py` | Modular per-type text extractors (`.txt`, `.pdf`, `.doc`/`.docx`, `.xls`/`.xlsx`, `.ppt`/`.pptx`, `.odt`, `.rtf`) + unified `documents_index` manager |
| Whoosh Search | `DeepSearch/search/document_search.py` | Read-only unified search across `documents_index` with batched MySQL verification (legacy `search*.py` delegate here) |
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
