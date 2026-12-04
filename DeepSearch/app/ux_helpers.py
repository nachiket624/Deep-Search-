"""UX helpers: file-type icons, human-readable sizes, context menu, and rich preview."""

import os
import platform
import subprocess
from PySide6 import QtCore, QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
import qtawesome as qta

_ICON_CACHE = {}

_EXT_ICON_MAP = {
    "folder": ("fa5s.folder", "#fbbf24"),
    "": ("fa5s.folder", "#fbbf24"),
    ".pdf": ("fa5s.file-pdf", "#ef4444"),
    ".doc": ("fa5s.file-word", "#3b82f6"),
    ".docx": ("fa5s.file-word", "#3b82f6"),
    ".odt": ("fa5s.file-word", "#3b82f6"),
    ".xls": ("fa5s.file-excel", "#10b981"),
    ".xlsx": ("fa5s.file-excel", "#10b981"),
    ".ppt": ("fa5s.file-powerpoint", "#f97316"),
    ".pptx": ("fa5s.file-powerpoint", "#f97316"),
    ".txt": ("fa5s.file-alt", "#94a3b8"),
    ".rtf": ("fa5s.file-alt", "#94a3b8"),
    ".zip": ("fa5s.file-archive", "#eab308"),
    ".rar": ("fa5s.file-archive", "#eab308"),
    ".7z": ("fa5s.file-archive", "#eab308"),
    ".tar": ("fa5s.file-archive", "#eab308"),
    ".gz": ("fa5s.file-archive", "#eab308"),
    ".exe": ("fa5s.cog", "#a855f7"),
    ".msi": ("fa5s.cog", "#a855f7"),
    ".sh": ("fa5s.terminal", "#22c55e"),
    ".bat": ("fa5s.terminal", "#22c55e"),
}

_GROUP_ICON_MAP = {
    (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".webp", ".tiff"): ("fa5s.file-image", "#ec4899"),
    (".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a", ".alac"): ("fa5s.file-audio", "#06b6d4"),
    (".mp4", ".mkv", ".mov", ".avi", ".flv", ".wmv", ".webm", ".mpeg"): ("fa5s.file-video", "#8b5cf6"),
}

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}


def get_file_icon(file_type: str):
    """Return a cached QIcon for a file extension or 'folder'."""
    key = (file_type or "").lower()
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]

    spec = _EXT_ICON_MAP.get(key)
    if spec is None:
        for exts, candidate in _GROUP_ICON_MAP.items():
            if key in exts:
                spec = candidate
                break
    if spec is None:
        spec = ("fa5s.file", "#cbd5e1")

    icon = qta.icon(spec[0], color=spec[1])
    _ICON_CACHE[key] = icon
    return icon


def format_size(num_bytes, file_type: str = "") -> str:
    """Format byte count into human-readable units."""
    if (file_type or "").lower() in ("folder", ""):
        return "—"
    try:
        size = float(num_bytes or 0)
    except (TypeError, ValueError):
        return "0 B"
    if size < 1024:
        return f"{int(size)} B"
    for unit in ("KB", "MB", "GB", "TB"):
        size /= 1024.0
        if size < 1024.0:
            return f"{size:.1f} {unit}"
    return f"{size:.1f} PB"


class SizeTableItem(QtWidgets.QTableWidgetItem):
    """QTableWidgetItem displaying human-readable size while sorting numerically."""

    def __init__(self, raw_bytes, file_type: str = ""):
        super().__init__(format_size(raw_bytes, file_type))
        try:
            self._bytes = int(raw_bytes or 0)
        except (TypeError, ValueError):
            self._bytes = 0
        self.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

    def __lt__(self, other):
        if isinstance(other, SizeTableItem):
            return self._bytes < other._bytes
        return super().__lt__(other)


def open_path(path: str, reveal_folder: bool = False):
    """Open a file or reveal its containing folder across OSes."""
    if not path:
        return
    system = platform.system()
    if reveal_folder:
        folder = path if os.path.isdir(path) else os.path.dirname(path)
        if system == "Windows" and os.path.exists(path):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        elif system == "Darwin" and os.path.exists(folder):
            subprocess.Popen(["open", folder])
        elif os.path.exists(folder):
            subprocess.Popen(["xdg-open", folder])
        return

    if not os.path.exists(path):
        return
    if system == "Windows":
        os.startfile(path)
    elif system == "Darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class RichPreviewPane(QtWidgets.QFrame):
    """Right-side preview panel with metadata pinned at top and content centered."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("richPreviewPane")
        self.setMinimumWidth(240)
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Top Metadata Card
        meta_card = QtWidgets.QFrame(self)
        meta_card.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        meta_layout = QtWidgets.QVBoxLayout(meta_card)
        meta_layout.setContentsMargins(10, 8, 10, 8)
        meta_layout.setSpacing(4)

        self.title_label = QtWidgets.QLabel("No file selected", meta_card)
        self.title_label.setWordWrap(True)
        self.title_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.title_label.setStyleSheet("font-weight: 700; font-size: 14px;")
        meta_layout.addWidget(self.title_label)

        self.meta_label = QtWidgets.QLabel("", meta_card)
        self.meta_label.setWordWrap(True)
        self.meta_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.meta_label.setStyleSheet("font-size: 12px; opacity: 0.85;")
        meta_layout.addWidget(self.meta_label)
        layout.addWidget(meta_card, 0, Qt.AlignTop)

        # Centered Content Area
        self.content_area = QtWidgets.QWidget(self)
        content_layout = QtWidgets.QVBoxLayout(self.content_area)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setAlignment(Qt.AlignCenter)

        self.image_label = QtWidgets.QLabel(self.content_area)
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setVisible(False)
        content_layout.addWidget(self.image_label, 1, Qt.AlignCenter)

        self.text_edit = QtWidgets.QTextEdit(self.content_area)
        self.text_edit.setReadOnly(True)
        self.text_edit.setPlaceholderText("Select a file to preview...")
        content_layout.addWidget(self.text_edit, 1)

        layout.addWidget(self.content_area, 1)

    def clear_preview(self):
        self.title_label.setText("No file selected")
        self.meta_label.setText("")
        self.image_label.clear()
        self.image_label.setVisible(False)
        self.text_edit.clear()
        self.text_edit.setVisible(True)

    def show_entry(self, name: str, path: str, ftype: str, mtime: str, size_text: str):
        self.title_label.setText(name or os.path.basename(path))
        self.meta_label.setText(f"Type: {ftype or 'folder'}\nSize: {size_text}\nModified: {mtime}\nPath: {path}")

        ext = os.path.splitext(path)[1].lower()
        if ext in IMAGE_EXTS and os.path.isfile(path):
            pix = QPixmap(path)
            if not pix.isNull():
                self.image_label.setPixmap(pix.scaled(280, 240, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                self.image_label.setVisible(True)
                self.text_edit.setVisible(False)
                return

        self.image_label.setVisible(False)
        self.text_edit.setVisible(True)
        if not path or not os.path.exists(path):
            self.text_edit.setPlainText("(File not accessible from this environment)")
            return
        if os.path.isdir(path):
            try:
                items = sorted(os.listdir(path))[:50]
                self.text_edit.setPlainText("\n".join(items) if items else "(Empty folder)")
            except Exception as exc:
                self.text_edit.setPlainText(f"Unable to list folder: {exc}")
            return

        try:
            from core.extractors import extract_text
            text = extract_text(path)
            self.text_edit.setPlainText(text[:4000] if text else "(Binary file — no text preview)")
        except Exception as exc:
            self.text_edit.setPlainText(f"Preview unavailable: {exc}")


def show_table_context_menu(win, pos):
    """Display a right-click context menu for the selected table row."""
    from app.menu_actions import _copy_selection, _transfer_selected

    row = win.tableWidget.rowAt(pos.y())
    if row < 0:
        return
    win.tableWidget.selectRow(row)
    path_item = win.tableWidget.item(row, 1)
    path = path_item.text() if path_item else ""

    menu = QtWidgets.QMenu(win)
    menu.addAction("Open", lambda: open_path(path, reveal_folder=False))
    menu.addAction("Open Containing Folder", lambda: open_path(path, reveal_folder=True))
    menu.addSeparator()
    menu.addAction("Copy Full Path", lambda: _copy_selection(win, col=1))
    menu.addAction("Copy Name", lambda: _copy_selection(win, col=0))
    menu.addSeparator()
    menu.addAction("Copy to Folder...", lambda: _transfer_selected(win, move=False))
    menu.addAction("Move to Folder...", lambda: _transfer_selected(win, move=True))
    if hasattr(win, "actionPreview"):
        menu.addSeparator()
        menu.addAction("Toggle Preview", win.actionPreview.trigger)
    menu.exec(win.tableWidget.viewport().mapToGlobal(pos))
