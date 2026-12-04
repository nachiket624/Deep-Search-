# 🔍 Deep Search

An open-source, cross-platform desktop file search and real-time metadata indexing application powered by **PySide6**, **SQLite (WAL)**, and **Watchdog**, with full **Docker + noVNC** and **Windows Beta Installer** support.

---

## ✨ Features

- ⚡ **Instant Metadata Search:** Sub-millisecond local queries over file & folder metadata (`name`, `path`, `type`, `modification_time`, `size`) using SQLite 3 in WAL mode.
- 🔄 **Real-Time OS File Monitoring:** Automatically indexes file and folder creations, modifications, renames/moves, and deletions in the background (`watchdog`).
- 🔎 **Spotlight Search Overlay:** Press `Ctrl+Space` (or `Ctrl+Alt+Space` globally on Windows) for a floating Spotlight-style quick search bar.
- 🎛️ **Quick Filters & Advanced Search (`F7`):** Filter by `Everything`, `Document`, `Audio`, `Picture`, `Video`, `Folder`, `Executable`, `Compressed`, plus `Match Case`, `Whole Word`, `Match Path`, `Regex`, date range, and file size.
- 🎨 **Multi-Theme Modern UI:** Switch between 5 built-in themes (`Midnight Indigo`, `Light Slate`, `Emerald Forest`, `Sunset Amber`, `Nordic Frost`) via `File -> Theme`.
- 📋 **Full Desktop Menu Bar:** Includes `File` (Export CSV/JSON, Open/Close File List), `Edit` (Copy/Move to Folder, Invert Selection), `View` (Preview pane `Alt+P`, Zoom, Sort by, On Top), `Bookmarks` (`Ctrl+D`), `Tools`, and `Help`.
- 🐳 **Dockerized with Browser UI:** Run the full app + background monitor in Docker and access the GUI in any browser via **noVNC** (`http://localhost:6080`).

---

## 🏗️ Project Structure

```text
Deep-Search-/
├── DeepSearch/
│   ├── main.py                  # PySide6 desktop GUI & live DB sync
│   ├── app/
│   │   ├── modern_theme.py      # 5-theme QSS palette builder
│   │   ├── menu_actions.py      # File/Edit/View/Search/Bookmarks/Tools/Help
│   │   ├── spotlight.py         # Floating Spotlight Search overlay
│   │   ├── loaddialogs.py       # Advanced Search & result dialogs
│   │   └── advancesearch.py     # SQLite advanced query builder
│   ├── dbconnection/
│   │   └── db_utils.py          # SQLite (WAL) connection & schema/indexes
│   ├── core/                    # Modular document extractors & Whoosh manager
│   ├── search/                  # Unified document search modules
│   └── services/
│       └── filemonitor.py       # Background OS-level metadata monitor
├── installer/                   # Windows Beta Installer & Uninstaller
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
└── CHANGELOG.md
```

---

## 🚀 Quick Start

### Option 1: Docker + noVNC (Recommended)
1. Copy the environment template:
   ```sh
   cp .env.example .env
   ```
   *(Set `HOST_DATA_DIR` in `.env` to the host folder you want indexed.)*
2. Build and start the containers:
   ```sh
   docker compose up --build -d
   ```
3. Open **http://localhost:6080/vnc.html?autoconnect=1&resize=scale** in your browser.

### Option 2: Local Python Environment
1. Create a Python 3.12 virtual environment and install dependencies:
   ```sh
   python -m venv .venv
   # Windows PowerShell: .\.venv\Scripts\Activate.ps1
   # Linux/macOS:        source .venv/bin/activate
   pip install -r DeepSearch/requirements-local.txt
   ```
2. Start the background metadata monitor and GUI:
   ```sh
   python DeepSearch/services/filemonitor.py
   python DeepSearch/main.py
   ```

### Option 3: Windows Beta Installer
Run [installer/DeepSearch-Beta-Setup.bat](installer/DeepSearch-Beta-Setup.bat) to install **Deep Search (Beta)** with Desktop/Start Menu shortcuts, auto-started background monitoring, and Windows Add/Remove Programs uninstaller support.

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Ctrl+Space` / `Ctrl+Alt+Space` | Open **Spotlight Search** |
| `F7` | Open **Advanced Search** |
| `Alt+P` | Toggle **Preview** pane |
| `F5` | Refresh results |
| `Ctrl+D` | Add search to **Bookmarks** |
| `Ctrl+S` | Export results (CSV / JSON) |

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!
1. Fork the repository
2. Create a feature branch (`git checkout -b feat/my-feature`)
3. Commit your changes (`git commit -m "feat: add my feature"`)
4. Push to your branch (`git push origin feat/my-feature`)
5. Open a Pull Request

See [CHANGELOG.md](CHANGELOG.md) for detailed architecture notes and change history.

---

## 📜 License

Licensed under the **MIT License**.

## 📧 Maintainers

- **Nachiket Parjane** — [nachiket2424@gmail.com](mailto:nachiket2424@gmail.com)
- **Kartik Patare** — [kartikpatare1823@gmail.com](mailto:kartikpatare1823@gmail.com)
