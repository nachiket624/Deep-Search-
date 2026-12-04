from PySide6 import QtWidgets
from PySide6 import QtCore
from PySide6.QtGui import QAction, QActionGroup, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import *
import sys
import os
import json
import re
import time
from getpass import getpass
# from qt_material import apply_stylesheet
import qdarktheme
import qtawesome as qta
from app.MainWindow import Ui_MainWindow
from app.global_hotkey import GlobalCtrlDoubleSpaceListener
from app.menu_actions import setup_all_menus
from app.modern_theme import DEFAULT_THEME, apply_modern_theme, get_available_themes
from app.spotlight import SpotlightDialog
from app.ux_helpers import (
    RichPreviewPane,
    SizeTableItem,
    get_file_icon,
    open_path,
    show_table_context_menu,
)
import app.loaddialogs as loaddialogs
from dbconnection.db_utils import ALLOWED_EXTENSIONS, create_table, get_db_connection

EXTENSION_GROUPS = {
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a", ".alac"},
    "Document": {".doc", ".docx", ".pdf", ".txt", ".xlsx", ".xls", ".ppt", ".pptx", ".odt", ".rtf"},
    "Picture": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".svg", ".webp"},
    "Video": {".mp4", ".mkv", ".mov", ".avi", ".flv", ".wmv", ".webm", ".mpeg"},
    "Executable": {".exe", ".bat", ".sh", ".app", ".msi"},
    "Compressed": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso"},
}
HOME_DIR = os.path.expanduser("~")
CONFIG_FILE = os.path.join(HOME_DIR, ".myapp_config.json")
KEY_FILE = os.path.join(HOME_DIR, ".myapp_key.key")
THEME_FILE = os.path.join(HOME_DIR, ".myapp_theme.json")
MAX_LOG_SIZE_MB = 20
LOG_FILE = os.path.join(os.getenv("LOG_DIR", "."), "deepsearchapp.log")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "dbdeepsearch")

basedir = os.path.dirname(os.path.abspath(__file__))
try:
    from ctypes import windll
    myappid = 'Nexatech.DeepSearch.1.0.0'
    windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
except ImportError:
    pass


def get_enabled_actions(actions):
    return [action for action in actions if action.isChecked()]

def fetch_all_files():
    """Fetch all file records from the SQLite database."""
    conn = get_db_connection(use_database=True)
    if conn is None:
        return []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT name, path, type, modification_time, size FROM files ORDER BY updated_at DESC LIMIT 200")
        data = cursor.fetchall()
        cursor.close()
        return data
    finally:
        conn.close()


def get_db_fingerprint():
    """Return (row_count, latest_updated_at) to detect background monitor changes."""
    conn = get_db_connection(use_database=True)
    if conn is None:
        return None
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*), COALESCE(MAX(updated_at), '') FROM files")
        row = cursor.fetchone()
        cursor.close()
        return tuple(row) if row else (0, "")
    except Exception:
        return None
    finally:
        conn.close()
    
def search_files_in_db(
    filename="",
    filetypes=None,
    match_case=False,
    match_whole_word=False,
    match_path=False,
    enable_regex=False,
):
    """Query indexed files with category, case, whole-word, path, and regex filters."""
    conn = get_db_connection(use_database=True)
    if not conn:
        return []

    selected = [ft for ft in (filetypes or []) if ft != "Everything"]
    include_folder = "Folder" in selected
    typelist = sorted({ext for ft in selected if ft in EXTENSION_GROUPS for ext in EXTENSION_GROUPS[ft]})

    clauses = []
    params = []

    if filename and not enable_regex:
        target_col = "path" if match_path else "name"
        if match_case:
            escaped = filename.replace("[", "[[]").replace("*", "[*]").replace("?", "[?]")
            clauses.append(f"{target_col} GLOB ?")
            params.append(f"*{escaped}*")
        else:
            clauses.append(f"LOWER({target_col}) LIKE LOWER(?)")
            params.append(f"%{filename}%")

    if typelist and include_folder:
        placeholders = ", ".join(["?"] * len(typelist))
        clauses.append(f"(type IN ({placeholders}) OR type = '' OR type = 'folder')")
        params.extend(typelist)
    elif typelist:
        placeholders = ", ".join(["?"] * len(typelist))
        clauses.append(f"type IN ({placeholders})")
        params.extend(typelist)
    elif include_folder:
        clauses.append("(type = '' OR type = 'folder')")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"SELECT name, path, type, modification_time, size FROM files {where_sql} LIMIT 200"

    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, tuple(params))
        results = cursor.fetchall()
        cursor.close()
    finally:
        conn.close()

    if filename and (enable_regex or match_whole_word):
        flags = 0 if match_case else re.IGNORECASE
        pattern_str = filename if enable_regex else rf"\b{re.escape(filename)}\b"
        try:
            pattern = re.compile(pattern_str, flags)
            key = "path" if match_path else "name"
            results = [r for r in results if pattern.search(r.get(key) or "")]
        except re.error:
            return []

    return results
class MainWindow(QtWidgets.QMainWindow, Ui_MainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        self.w = None
        self.w1 = None
        self.spotlight_dialog = None
        self._force_quit = False
        self.setupUi(self)
        self.setWindowTitle("Deep Search")
        self.setWindowIcon(QIcon(os.path.join(basedir, 'assets', 'icon.png')))
        self.resize(1180, 720)
        self.current_theme = self.load_saved_theme()
        self.setup_modern_ui()
        setup_all_menus(self)
        self._last_db_fingerprint = None
        self._sync_timer = QtCore.QTimer(self)
        self._sync_timer.setInterval(500)
        self._sync_timer.timeout.connect(self._sync_if_db_changed)
        self._setup_spotlight_shortcuts()
        self._setup_tray_icon()
        QtCore.QTimer.singleShot(0, self.post_ui_load)
        adjicon = qta.icon('ei.adjust-alt', color='#818cf8')
        self.advsearchbtn.setIcon(adjicon)
        self.advsearchbtn.setText(" Filters")
        self.advsearchbtn.setToolTip("Open Advanced Search (F7)")
        self.advsearchbtn.clicked.connect(self.showadvsearchdig)

        self.spotlightbtn = QtWidgets.QPushButton(" Spotlight", self.Mainpage)
        self.spotlightbtn.setIcon(qta.icon('fa5s.bolt', color='#fbbf24'))
        self.spotlightbtn.setToolTip("Open Spotlight Search (Ctrl + Space ×2 or Ctrl+K)")
        self.spotlightbtn.setCursor(QtCore.Qt.PointingHandCursor)
        self.spotlightbtn.clicked.connect(self.show_spotlight)
        self.horizontalLayout_2.addWidget(self.spotlightbtn)
        self.lineeditsearch.returnPressed.connect(self.Search)
        self.actionSettings.triggered.connect(lambda: self.stackedWidget.setCurrentIndex(1))
        browsefile_icon = qta.icon('ph.folder-notch-open-fill', color="#fbbf24")
        self.openindexdir.setIcon(browsefile_icon)
        self.openindexdir.setText(" Browse")
        self.cancelBtn.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(0))
        self.openindexdir.clicked.connect(self.select_folder)
        self.music = self.actionAudio
        self.doc = self.actionDocument
        self.picture = self.actionPicture
        self.video = self.actionVideo
        self.folder = self.actionFolder
        self.exe = self.actionExecutable
        self.compressed = self.actionCompressed
        self.music.triggered.connect(self.Search)
        self.doc.triggered.connect(self.Search)
        self.picture.triggered.connect(self.Search)
        self.video.triggered.connect(self.Search)
        self.folder.triggered.connect(self.Search)
        self.exe.triggered.connect(self.Search)
        self.compressed.triggered.connect(self.Search)
        self.actionEverything.triggered.connect(self.Search)
    
    def setup_modern_ui(self):
        # Add breathing room and clean spacing to the main page & search bar
        self.gridLayout.setContentsMargins(16, 10, 16, 8)
        self.verticalLayout.setSpacing(8)
        self.verticalLayout_2.setSpacing(8)
        self.horizontalLayout_2.setSpacing(10)
        self.verticalLayout.setStretch(0, 0)
        self.verticalLayout.setStretch(1, 1)
        self.verticalLayout.setStretch(2, 0)

        # Search input polish + 200ms live debounced search
        self.lineeditsearch.setPlaceholderText("Search indexed files by name (live) or click Filters (F7)...")
        self.lineeditsearch.setClearButtonEnabled(True)
        search_icon = qta.icon('fa5s.search', color='#94a3b8')
        self.lineeditsearch.addAction(search_icon, QLineEdit.LeadingPosition)
        self._search_debounce = QtCore.QTimer(self)
        self._search_debounce.setSingleShot(True)
        self._search_debounce.setInterval(200)
        self._search_debounce.timeout.connect(self.Search)
        self.lineeditsearch.textChanged.connect(lambda _t: self._search_debounce.start())

        # Table polish + double-click open + right-click context menu
        self.tableWidget.setAlternatingRowColors(True)
        self.tableWidget.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tableWidget.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tableWidget.setIconSize(QtCore.QSize(18, 18))
        self.tableWidget.horizontalHeader().setStretchLastSection(False)
        self.tableWidget.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.tableWidget.cellDoubleClicked.connect(self._open_row_file)
        self.tableWidget.setContextMenuPolicy(QtCore.Qt.CustomContextMenu)
        self.tableWidget.customContextMenuRequested.connect(lambda pos: show_table_context_menu(self, pos))

        # Clear placeholder labels from Designer
        self.processlabel.setStyleSheet("")
        self.processlabel.setText("Ready")
        self.dbconnectioninfo.setStyleSheet("color: #94a3b8; font-size: 12px;")
        self.dbconnectioninfo.setText("")

        # Empty-state overlay inside table
        self.empty_label = QtWidgets.QLabel(
            "No matching files found — try clearing filters or adding folders in Tools -> Options",
            self.tableWidget,
        )
        self.empty_label.setAlignment(QtCore.Qt.AlignCenter)
        self.empty_label.setStyleSheet("color: #64748b; font-size: 13px; background: transparent;")
        self.empty_label.setVisible(False)

        # Resizable table + collapsible right-side Rich Preview Pane (View -> Preview, Alt+P)
        self.preview_pane = RichPreviewPane(self.Mainpage)
        self.preview_pane.setVisible(False)

        self.main_splitter = QtWidgets.QSplitter(QtCore.Qt.Horizontal, self.Mainpage)
        self.main_splitter.setChildrenCollapsible(False)
        self.horizontalLayout.removeWidget(self.tableWidget)
        self.main_splitter.addWidget(self.tableWidget)
        self.main_splitter.addWidget(self.preview_pane)
        self.main_splitter.setStretchFactor(0, 3)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setSizes([820, 320])
        self.horizontalLayout.addWidget(self.main_splitter)
        self.tableWidget.itemSelectionChanged.connect(self._update_preview_pane)

        # Inline quick-filter bar synced with Search menu actions
        self.setup_filter_bar()
        self.setup_watched_folders_settings()

    def setup_filter_bar(self):
        self.filter_bar_widget = QtWidgets.QWidget(self.Mainpage)
        self.filter_bar_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        filter_bar = QtWidgets.QHBoxLayout(self.filter_bar_widget)
        filter_bar.setContentsMargins(0, 0, 0, 0)
        filter_bar.setSpacing(6)
        self._category_buttons = {}
        category_group = QtWidgets.QButtonGroup(self)
        category_group.setExclusive(True)

        category_map = [
            ("Everything", self.actionEverything),
            ("Document", self.actionDocument),
            ("Audio", self.actionAudio),
            ("Picture", self.actionPicture),
            ("Video", self.actionVideo),
            ("Folder", self.actionFolder),
            ("Executable", self.actionExecutable),
            ("Compressed", self.actionCompressed),
        ]
        for label, action in category_map:
            btn = QtWidgets.QPushButton(label, self.Mainpage)
            btn.setCheckable(True)
            btn.setChecked(action.isChecked())
            btn.setProperty("filterPill", True)
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, a=action: (a.setChecked(True), self.Search()))
            action.toggled.connect(lambda checked, b=btn: b.setChecked(checked))
            category_group.addButton(btn)
            filter_bar.addWidget(btn)
            self._category_buttons[label] = btn

        filter_bar.addStretch(1)

        option_map = [
            ("Aa", "Match Case (Ctrl+I)", self.actionMatch_Case),
            ("W", "Match Whole Word (Ctrl+B)", self.actionMatch_Whole_Word),
            ("Path", "Match Path (Ctrl+U)", self.actionMatch_Path),
            (".*", "Enable Regex (Ctrl+R)", self.actionEnable_Regex),
        ]
        for text, tip, action in option_map:
            btn = QtWidgets.QPushButton(text, self.Mainpage)
            btn.setCheckable(True)
            btn.setChecked(action.isChecked())
            btn.setToolTip(tip)
            btn.setProperty("filterPill", True)
            btn.setCursor(QtCore.Qt.PointingHandCursor)
            btn.toggled.connect(action.setChecked)
            action.toggled.connect(btn.setChecked)
            action.toggled.connect(lambda _c=False: self.Search())
            filter_bar.addWidget(btn)

        self.verticalLayout_2.addWidget(self.filter_bar_widget)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "empty_label") and self.empty_label.isVisible():
            self.empty_label.setGeometry(self.tableWidget.viewport().rect())

    def _open_row_file(self, row, _col):
        item = self.tableWidget.item(row, 1)
        if item:
            open_path(item.text(), reveal_folder=False)

    def _update_preview_pane(self):
        if not self.preview_pane.isVisible():
            return
        row = self.tableWidget.currentRow()
        if row < 0:
            self.preview_pane.clear_preview()
            return
        name = self.tableWidget.item(row, 0).text() if self.tableWidget.item(row, 0) else ""
        path = self.tableWidget.item(row, 1).text() if self.tableWidget.item(row, 1) else ""
        ftype = self.tableWidget.item(row, 2).text() if self.tableWidget.item(row, 2) else ""
        mtime = self.tableWidget.item(row, 3).text() if self.tableWidget.item(row, 3) else ""
        size_text = self.tableWidget.item(row, 4).text() if self.tableWidget.item(row, 4) else ""
        self.preview_pane.show_entry(name, path, ftype, mtime, size_text)

    def setup_watched_folders_settings(self):
        """Replace legacy MySQL credentials form with a Watched Folders manager."""
        from services.filemonitor import get_internal_drives, save_watch_dirs

        for w in (self.label, self.dbusername, self.label_2, self.dbpass, self.label_3, self.pathindexdir, self.openindexdir, self.btndbconnct):
            w.setVisible(False)

        title = QtWidgets.QLabel("Watched Folders (Real-Time Metadata Monitoring)", self.Settings)
        title.setStyleSheet("font-weight: 700; font-size: 15px;")
        self.verticalLayout_3.insertWidget(0, title)

        self.watch_list_widget = QtWidgets.QListWidget(self.Settings)
        for d in get_internal_drives():
            self.watch_list_widget.addItem(d)
        self.verticalLayout_3.insertWidget(1, self.watch_list_widget)

        btn_row = QtWidgets.QHBoxLayout()
        add_btn = QtWidgets.QPushButton("Add Folder...", self.Settings)
        rem_btn = QtWidgets.QPushButton("Remove Selected", self.Settings)
        apply_btn = QtWidgets.QPushButton("Save && Rescan", self.Settings)
        apply_btn.setObjectName("btndbconnct")

        def _add():
            folder = QFileDialog.getExistingDirectory(self, "Select Folder to Monitor")
            if folder and not self.watch_list_widget.findItems(folder, QtCore.Qt.MatchExactly):
                self.watch_list_widget.addItem(folder)

        def _remove():
            row = self.watch_list_widget.currentRow()
            if row >= 0:
                self.watch_list_widget.takeItem(row)

        def _apply():
            dirs = [self.watch_list_widget.item(i).text() for i in range(self.watch_list_widget.count())]
            save_watch_dirs(dirs)
            if not os.path.exists("/.dockerenv"):
                from services.filemonitor import start_background_monitor
                for obs in getattr(self, "_bg_observers", []) or []:
                    obs.stop()
                self._bg_observers = start_background_monitor()
            self.dbconnectioninfo.setText(f"Saved {len(dirs)} watched folder(s) & started rescan.")
            self.stackedWidget.setCurrentIndex(0)

        add_btn.clicked.connect(_add)
        rem_btn.clicked.connect(_remove)
        apply_btn.clicked.connect(_apply)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(rem_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(apply_btn)
        self.verticalLayout_3.insertLayout(2, btn_row)
        self.cancelBtn.setText("Back")

    def load_saved_theme(self) -> str:
        try:
            if os.path.exists(THEME_FILE):
                with open(THEME_FILE, "r") as f:
                    return json.load(f).get("theme", DEFAULT_THEME)
        except Exception:
            pass
        return DEFAULT_THEME

    def save_theme(self, theme_key: str):
        try:
            with open(THEME_FILE, "w") as f:
                json.dump({"theme": theme_key}, f)
        except Exception:
            pass

    def setup_theme_menu(self):
        self.menuFile.removeAction(self.actionTheam)
        self.setup_theme_menu_into(self.menuFile)

    def setup_theme_menu_into(self, target_menu):
        self.theme_menu = QtWidgets.QMenu("Theme", target_menu)
        target_menu.addMenu(self.theme_menu)
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        for key, label in get_available_themes():
            action = QAction(label, self)
            action.setCheckable(True)
            action.setChecked(key == self.current_theme)
            action.triggered.connect(lambda _checked=False, k=key: self.select_theme(k))
            theme_group.addAction(action)
            self.theme_menu.addAction(action)

    def select_theme(self, theme_key: str):
        app = QtWidgets.QApplication.instance()
        self.current_theme = apply_modern_theme(app, theme_key, qdarktheme)
        app.style().unpolish(self)
        app.style().polish(self)
        self.update()
        self.save_theme(self.current_theme)
        self.processlabel.setText(f"Theme changed to {self.current_theme.replace('_', ' ').title()}")

    def post_ui_load(self):
        create_table()
        self._last_db_fingerprint = get_db_fingerprint()
        self.data = fetch_all_files() or []
        self.tableWidget.setRowCount(len(self.data))
        self.tablestyle()
        self.update_table()
        self.processlabel.setText(f"Ready • {len(self.data)} files loaded")
        self._sync_timer.start()
        if not os.path.exists("/.dockerenv"):
            try:
                from services.filemonitor import start_background_monitor
                self._bg_observers = start_background_monitor()
            except Exception as exc:
                print(f"Background monitor error: {exc}")

    def _sync_if_db_changed(self):
        if getattr(self, "_active_file_list", None):
            return
        fp = get_db_fingerprint()
        if fp is None or fp == self._last_db_fingerprint:
            return
        self._last_db_fingerprint = fp
        if self.lineeditsearch.text().strip() or not self.actionEverything.isChecked():
            self.Search()
        else:
            self.data = fetch_all_files() or []
            self.update_table()
            self.processlabel.setText(f"Live sync • {len(self.data)} files loaded")
       
    
    def load_or_create_key(self):
        from cryptography.fernet import Fernet

        if os.path.exists(KEY_FILE):
            with open(KEY_FILE, "rb") as f:
                return f.read()
        key = Fernet.generate_key()
        with open(KEY_FILE, "wb") as f:
            f.write(key)
        return key

    def encrypt(self, text, fernet):
        return fernet.encrypt(text.encode()).decode()

    def decrypt(self, token, fernet):
        return fernet.decrypt(token.encode()).decode()

    def loginwindow(self):
        from cryptography.fernet import Fernet

        self.stackedWidget.setCurrentIndex(1)
        key = self.load_or_create_key()
        fernet = Fernet(key)
        self.btndbconnct.clicked.connect(lambda: self.save_credentials(fernet))

    def save_credentials(self, fernet):
        username = self.dbusername.text()
        password = self.dbpass.text()
        if not username or not password:
            return
        data = {
            "username": self.encrypt(username, fernet),
            "password": self.encrypt(password, fernet)
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f, indent=2)
        os.chmod(CONFIG_FILE, 0o600)

    def load_credentials(self):
        return None, None
        

    def select_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder_path:
            self.pathindexdir.setText(folder_path)
    def tablestyle(self):
        self.tableWidget.verticalHeader().setDefaultSectionSize(38)
        table_header = ["Name", "Path", "Type", "Modification Time", "Size"]
        self.tableWidget.setHorizontalHeaderLabels(table_header)
        column_widths = [260, 460, 90, 190, 110]
        for col, width in enumerate(column_widths):
            self.tableWidget.setColumnWidth(col, width)

    def update_table(self):
        if not self.data:
            self.tableWidget.setRowCount(0)
            if hasattr(self, "empty_label"):
                self.empty_label.setGeometry(self.tableWidget.viewport().rect())
                self.empty_label.setVisible(True)
            return

        if hasattr(self, "empty_label"):
            self.empty_label.setVisible(False)

        was_sorting = self.tableWidget.isSortingEnabled()
        self.tableWidget.setSortingEnabled(False)
        self.tableWidget.setRowCount(len(self.data))
        for row, entry in enumerate(self.data):
            ftype = entry.get("type", "") or ""
            name_item = QTableWidgetItem(get_file_icon(ftype), entry.get("name", "N/A"))
            self.tableWidget.setItem(row, 0, name_item)
            self.tableWidget.setItem(row, 1, QTableWidgetItem(entry.get("path", "N/A")))
            self.tableWidget.setItem(row, 2, QTableWidgetItem(ftype or "folder"))
            self.tableWidget.setItem(row, 3, QTableWidgetItem(str(entry.get("modification_time", "N/A"))))
            self.tableWidget.setItem(row, 4, SizeTableItem(entry.get("size", 0), ftype))
        self.tableWidget.setSortingEnabled(was_sorting)

    def Search(self):
        actions = [
            self.actionEverything,
            self.music,
            self.doc,
            self.picture,
            self.video,
            self.folder,
            self.exe,
            self.compressed,
        ]
        enabled_actions = get_enabled_actions(actions)
        filetype = [action.text() for action in enabled_actions]

        filename = self.lineeditsearch.text().strip()
        results = search_files_in_db(
            filename,
            filetype,
            match_case=self.actionMatch_Case.isChecked(),
            match_whole_word=self.actionMatch_Whole_Word.isChecked(),
            match_path=self.actionMatch_Path.isChecked(),
            enable_regex=self.actionEnable_Regex.isChecked(),
        )
        self.data = results or []
        self.update_table()
        active_cat = filetype[0] if filetype else "Everything"
        self.processlabel.setText(f"Filter: {active_cat} • {len(self.data)} matching files")
        if getattr(self, "_on_top_mode", "never") == "searching":
            self.setWindowFlag(QtCore.Qt.WindowStaysOnTopHint, bool(filename))
            self.show()

    def _setup_spotlight_shortcuts(self):
        self._last_ctrl_space_ts = 0.0
        app = QtWidgets.QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

        self._global_hotkey = GlobalCtrlDoubleSpaceListener(self)
        self._global_hotkey.triggered.connect(self.show_spotlight)
        self._global_hotkey.start()

        for seq in ("Ctrl+K", "Ctrl+Alt+Space"):
            sc = QShortcut(QKeySequence(seq), self)
            sc.setContext(QtCore.Qt.ApplicationShortcut)
            sc.activated.connect(self.show_spotlight)

        # Global Ctrl+Alt+Space hotkey on Windows (avoids Win+I Windows Settings conflict)
        if os.name == "nt":
            try:
                from ctypes import windll
                # MOD_ALT (0x0001) | MOD_CONTROL (0x0002), VK_SPACE (0x20)
                windll.user32.RegisterHotKey(int(self.winId()), 1, 0x0001 | 0x0002, 0x20)
            except Exception:
                pass

    def _setup_tray_icon(self):
        if not QtWidgets.QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = None
            return
        self.tray_icon = QtWidgets.QSystemTrayIcon(QIcon(os.path.join(basedir, "assets", "icon.png")), self)
        self.tray_icon.setToolTip("Deep Search (Background Monitor & Spotlight Active)")
        tray_menu = QtWidgets.QMenu(self)
        open_act = QAction("Open Deep Search", self)
        open_act.triggered.connect(self.restore_main_window)
        spot_act = QAction("Spotlight Search (Ctrl + Space x2)", self)
        spot_act.triggered.connect(self.show_spotlight)
        exit_act = QAction("Exit", self)
        exit_act.triggered.connect(self.quit_application)
        tray_menu.addAction(open_act)
        tray_menu.addAction(spot_act)
        tray_menu.addSeparator()
        tray_menu.addAction(exit_act)
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(
            lambda reason: self.restore_main_window()
            if reason == QtWidgets.QSystemTrayIcon.DoubleClick
            else None
        )
        self.tray_icon.show()

    def restore_main_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit_application(self):
        self._force_quit = True
        if hasattr(self, "_global_hotkey") and self._global_hotkey:
            self._global_hotkey.stop()
        if getattr(self, "tray_icon", None):
            self.tray_icon.hide()
        QtWidgets.QApplication.quit()

    def closeEvent(self, event):
        if not self._force_quit and getattr(self, "tray_icon", None) and self.tray_icon.isVisible():
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                "Deep Search",
                "Running in background. Press Ctrl + Space x2 for Spotlight.",
                QtWidgets.QSystemTrayIcon.Information,
                2000,
            )
            return
        if hasattr(self, "_global_hotkey") and self._global_hotkey:
            self._global_hotkey.stop()
        super().closeEvent(event)

    def eventFilter(self, obj, event):
        if (
            event.type() == QtCore.QEvent.KeyPress
            and event.key() == QtCore.Qt.Key_Space
            and (event.modifiers() & QtCore.Qt.ControlModifier)
            and not event.isAutoRepeat()
        ):
            now = time.monotonic()
            if now - self._last_ctrl_space_ts <= 0.45:
                self._last_ctrl_space_ts = 0.0
                self.show_spotlight()
                return True
            self._last_ctrl_space_ts = now
        return super().eventFilter(obj, event)

    def nativeEvent(self, eventType, message):
        if os.name == "nt" and eventType == b"windows_generic_MSG":
            try:
                import ctypes
                from ctypes import wintypes

                msg = wintypes.MSG.from_address(int(message))
                if msg.message == 0x0312 and msg.wParam == 1:  # WM_HOTKEY
                    self.show_spotlight()
                    return True, 0
            except Exception:
                pass
        return super().nativeEvent(eventType, message)

    def show_spotlight(self):
        if self.spotlight_dialog is None:
            self.spotlight_dialog = SpotlightDialog(
                self,
                search_fn=lambda q: search_files_in_db(q, match_path=True),
            )
        self.spotlight_dialog.open_centered()

    def showadvsearchdig(self, checked):
        if self.w is None:
            self.w = loaddialogs.LoadAdvSearch(self)
            self.w.setAttribute(QtCore.Qt.WA_DeleteOnClose)
            self.w.show()
            self.w.destroyed.connect(self.clear_dialog_reference)
        else:
            self.w.raise_()
            self.w.activateWindow()

    def clear_dialog_reference(self):

        self.w = None
if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    apply_modern_theme(app, window.current_theme, qdarktheme)
    window.show()
    app.exec()
