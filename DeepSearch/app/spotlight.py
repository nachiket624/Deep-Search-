"""Floating Spotlight-style quick search overlay for Deep Search."""

import os
import platform
import subprocess
from PySide6 import QtCore, QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QKeySequence, QShortcut

from app.modern_theme import DEFAULT_THEME, THEMES


def _hex_to_rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha:.2f})"


class SpotlightDialog(QtWidgets.QDialog):
    """Frameless, always-on-top Spotlight search bar with live SQLite results."""

    def __init__(self, parent=None, search_fn=None):
        super().__init__(parent)
        self._search_fn = search_fn
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.Dialog | Qt.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedWidth(640)

        outer = QtWidgets.QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 22)

        self.card = QtWidgets.QFrame(self)
        self.card.setObjectName("spotlightCard")
        shadow = QtWidgets.QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(36)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 140))
        self.card.setGraphicsEffect(shadow)
        card_layout = QtWidgets.QVBoxLayout(self.card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(10)

        header_row = QtWidgets.QHBoxLayout()
        title_lbl = QtWidgets.QLabel("Spotlight Search", self.card)
        title_lbl.setObjectName("spotlightTitle")
        hint_lbl = QtWidgets.QLabel("Enter: Open  •  Esc: Close", self.card)
        hint_lbl.setObjectName("spotlightHint")
        header_row.addWidget(title_lbl)
        header_row.addStretch(1)
        header_row.addWidget(hint_lbl)
        card_layout.addLayout(header_row)

        self.query_input = QtWidgets.QLineEdit(self.card)
        self.query_input.setObjectName("spotlightInput")
        self.query_input.setPlaceholderText("Search files by name (e.g. report, .pdf, backup)...")
        self.query_input.setClearButtonEnabled(True)
        card_layout.addWidget(self.query_input)

        self.results_list = QtWidgets.QListWidget(self.card)
        self.results_list.setObjectName("spotlightList")
        self.results_list.setMaximumHeight(320)
        self.results_list.setVisible(False)
        card_layout.addWidget(self.results_list)

        outer.addWidget(self.card)

        self.query_input.textChanged.connect(self._on_query_changed)
        self.query_input.returnPressed.connect(self._open_selected)
        self.results_list.itemActivated.connect(lambda _item: self._open_selected())
        self.query_input.installEventFilter(self)

        QShortcut(QKeySequence("Escape"), self, self.hide)
        self.apply_theme(getattr(parent, "current_theme", DEFAULT_THEME))

    def apply_theme(self, theme_key: str):
        p = THEMES.get(theme_key, THEMES[DEFAULT_THEME])
        is_light = p.get("base_mode") == "light"
        card_bg = _hex_to_rgba(p["surface"], 0.78 if is_light else 0.72)
        glass_border = _hex_to_rgba("#0f172a" if is_light else "#ffffff", 0.22)
        input_bg = _hex_to_rgba(p["bg"], 0.62 if is_light else 0.55)
        list_bg = _hex_to_rgba(p["bg"], 0.58 if is_light else 0.50)
        item_hover = _hex_to_rgba(p["accent"], 0.22)
        self.card.setStyleSheet(
            f"""
            QFrame#spotlightCard {{
                background-color: {card_bg};
                border: 1.5px solid {glass_border};
                border-radius: 16px;
            }}
            QLabel#spotlightTitle {{
                color: {p['accent_focus']};
                font-weight: 700;
                font-size: 13px;
                background: transparent;
            }}
            QLabel#spotlightHint {{
                color: {p['text_muted']};
                font-size: 11px;
                background: transparent;
            }}
            QLineEdit#spotlightInput {{
                background-color: {input_bg};
                color: {p['text']};
                border: 1.5px solid {glass_border};
                border-radius: 11px;
                padding: 12px 14px;
                font-size: 15px;
            }}
            QLineEdit#spotlightInput:focus {{
                border: 1.5px solid {p['accent']};
            }}
            QListWidget#spotlightList {{
                background-color: {list_bg};
                color: {p['text']};
                border: 1px solid {glass_border};
                border-radius: 11px;
                padding: 4px;
                outline: none;
            }}
            QListWidget#spotlightList::item {{
                padding: 8px 10px;
                border-radius: 7px;
            }}
            QListWidget#spotlightList::item:hover {{
                background-color: {item_hover};
            }}
            QListWidget#spotlightList::item:selected {{
                background-color: {_hex_to_rgba(p['accent'], 0.85)};
                color: #ffffff;
            }}
            """
        )

    def open_centered(self):
        parent = self.parentWidget()
        if parent:
            self.apply_theme(getattr(parent, "current_theme", DEFAULT_THEME))
            if parent.isVisible() and not parent.isMinimized():
                geo = parent.frameGeometry()
                x = geo.center().x() - self.width() // 2
                y = geo.top() + 90
            else:
                screen = QtWidgets.QApplication.primaryScreen().availableGeometry()
                x = screen.center().x() - self.width() // 2
                y = screen.top() + 140
            self.move(x, y)
        self.show()
        self.raise_()
        self.activateWindow()
        self._force_foreground()
        self._focus_input()
        QtCore.QTimer.singleShot(30, self._focus_input)

    def _focus_input(self):
        self.activateWindow()
        self.query_input.setFocus(Qt.ActiveWindowFocusReason)
        self.query_input.selectAll()

    def _force_foreground(self):
        if os.name != "nt":
            return
        try:
            import ctypes
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            hwnd = int(self.winId())
            fg_hwnd = user32.GetForegroundWindow()
            cur_tid = kernel32.GetCurrentThreadId()
            fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0
            if fg_tid and fg_tid != cur_tid:
                user32.AttachThreadInput(fg_tid, cur_tid, True)
                user32.SetForegroundWindow(hwnd)
                user32.BringWindowToTop(hwnd)
                user32.AttachThreadInput(fg_tid, cur_tid, False)
            else:
                user32.SetForegroundWindow(hwnd)
        except Exception:
            pass

    def eventFilter(self, obj, event):
        if obj is self.query_input and event.type() == QtCore.QEvent.KeyPress:
            if event.key() == Qt.Key_Down and self.results_list.count() > 0:
                row = self.results_list.currentRow()
                self.results_list.setCurrentRow(min(self.results_list.count() - 1, row + 1))
                return True
            if event.key() == Qt.Key_Up and self.results_list.count() > 0:
                row = self.results_list.currentRow()
                self.results_list.setCurrentRow(max(0, row - 1))
                return True
        return super().eventFilter(obj, event)

    def _on_query_changed(self, text: str):
        query = text.strip()
        self.results_list.clear()
        if not query or not self._search_fn:
            self.results_list.setVisible(False)
            self.adjustSize()
            return

        results = self._search_fn(query) or []
        for entry in results[:12]:
            name = entry.get("name", "Unknown")
            path = entry.get("path", "")
            size = entry.get("size", 0)
            item = QtWidgets.QListWidgetItem(f"{name}   —   {path}  ({size} B)")
            item.setData(Qt.UserRole, path)
            self.results_list.addItem(item)

        if self.results_list.count() > 0:
            self.results_list.setCurrentRow(0)
            self.results_list.setVisible(True)
        else:
            empty = QtWidgets.QListWidgetItem("No matching files found")
            empty.setFlags(Qt.NoItemFlags)
            self.results_list.addItem(empty)
            self.results_list.setVisible(True)
        self.adjustSize()

    def _open_selected(self):
        item = self.results_list.currentItem()
        if not item:
            return
        path = item.data(Qt.UserRole)
        if not path:
            return
        if os.path.exists(path):
            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        self.hide()
