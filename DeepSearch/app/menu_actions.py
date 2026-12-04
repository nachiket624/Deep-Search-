"""Modular Everything-style menu bar actions and handlers for Deep Search."""

import csv
import json
import os
import shutil
from PySide6 import QtCore, QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QActionGroup


BOOKMARKS_FILE = os.path.join(os.path.expanduser("~"), ".myapp_bookmarks.json")


def _add_action(menu, text, slot=None, shortcut=None, checkable=False, checked=False, enabled=True, parent=None):
    """Create, configure, and append a QAction to a menu."""
    action = QAction(text, parent or menu)
    if shortcut:
        action.setShortcut(shortcut)
    if checkable:
        action.setCheckable(True)
        action.setChecked(checked)
    action.setEnabled(enabled)
    if slot is not None:
        action.triggered.connect(slot)
    menu.addAction(action)
    return action


def setup_all_menus(win):
    """Populate File, Edit, View, Search, Bookmarks, Tools, and Help menus on MainWindow."""
    win.menubar.clear()
    win._zoom_level = 0
    win._sort_col = 0
    win._sort_order = Qt.AscendingOrder
    win._active_file_list = None
    win._bookmarks = _load_bookmarks()

    _build_file_menu(win)
    _build_edit_menu(win)
    _build_view_menu(win)
    _build_search_menu(win)
    _build_bookmarks_menu(win)
    _build_tools_menu(win)
    _build_help_menu(win)


def _build_file_menu(win):
    m = win.menubar.addMenu("File")
    _add_action(m, "New Search Window", lambda _c=False: _new_window(win), "Ctrl+N", parent=win)
    _add_action(m, "Open File List...", lambda _c=False: _open_file_list(win), "Ctrl+O", parent=win)
    win.actionCloseFileList = _add_action(
        m, "Close File List", lambda _c=False: _close_file_list(win), enabled=False, parent=win
    )
    _add_action(m, "Close", win.close, "Ctrl+W", parent=win)
    m.addSeparator()
    _add_action(m, "Export...", lambda _c=False: _export_results(win), "Ctrl+S", parent=win)
    m.addSeparator()
    m.addAction(win.actionSettings)
    win.setup_theme_menu_into(m)
    m.addSeparator()
    _add_action(m, "Exit", QtWidgets.QApplication.quit, "Ctrl+Q", parent=win)


def _build_edit_menu(win):
    m = win.menubar.addMenu("Edit")
    _add_action(m, "Cut", lambda _c=False: win.lineeditsearch.cut(), "Ctrl+X", parent=win)
    _add_action(m, "Copy", lambda _c=False: _copy_selection(win), "Ctrl+C", parent=win)
    _add_action(m, "Paste", lambda _c=False: win.lineeditsearch.paste(), "Ctrl+V", parent=win)
    m.addSeparator()
    _add_action(m, "Copy to Folder...", lambda _c=False: _transfer_selected(win, move=False), parent=win)
    _add_action(m, "Move to Folder...", lambda _c=False: _transfer_selected(win, move=True), parent=win)
    m.addSeparator()
    _add_action(m, "Select All", win.tableWidget.selectAll, "Ctrl+A", parent=win)
    _add_action(m, "Invert Selection", lambda _c=False: _invert_selection(win), parent=win)
    m.addSeparator()
    adv = m.addMenu("Advanced")
    _add_action(adv, "Copy Full Path", lambda _c=False: _copy_selection(win, col=1), parent=win)
    _add_action(adv, "Copy Name", lambda _c=False: _copy_selection(win, col=0), parent=win)


def _build_view_menu(win):
    m = win.menubar.addMenu("View")
    _add_action(m, "Filters", lambda _c=False: win.showadvsearchdig(True), parent=win)
    win.actionPreview = _add_action(
        m, "Preview", lambda checked=False: _toggle_preview(win, checked), "Alt+P", checkable=True, parent=win
    )
    _add_action(
        m, "Status Bar", lambda checked=False: win.processlabel.setVisible(checked),
        checkable=True, checked=True, parent=win,
    )
    m.addSeparator()

    view_group = QActionGroup(win)
    view_group.setExclusive(True)
    for label, sc, row_h, checked in [
        ("Extra Large Thumbnails", "Ctrl+Shift+1", 72, False),
        ("Large Thumbnails", "Ctrl+Shift+2", 56, False),
        ("Medium Thumbnails", "Ctrl+Shift+3", 46, False),
        ("Details", "Ctrl+Shift+6", 38, True),
    ]:
        act = _add_action(
            m, label, lambda _c=False, h=row_h: win.tableWidget.verticalHeader().setDefaultSectionSize(h),
            sc, checkable=True, checked=checked, parent=win,
        )
        view_group.addAction(act)

    m.addSeparator()
    wsize = m.addMenu("Window Size")
    for label, sc, w, h in [
        ("Small", "Alt+1", 900, 560),
        ("Medium", "Alt+2", 1180, 720),
        ("Large", "Alt+3", 1440, 860),
    ]:
        _add_action(wsize, label, lambda _c=False, ww=w, hh=h: win.resize(ww, hh), sc, parent=win)
    _add_action(wsize, "Auto Fit", lambda _c=False: win.tableWidget.resizeColumnsToContents(), "Alt+4", parent=win)

    zoom = m.addMenu("Zoom")
    _add_action(zoom, "Zoom In", lambda _c=False: _adjust_zoom(win, 1), "Ctrl+=", parent=win)
    _add_action(zoom, "Zoom Out", lambda _c=False: _adjust_zoom(win, -1), "Ctrl+-", parent=win)
    zoom.addSeparator()
    _add_action(zoom, "Reset", lambda _c=False: _adjust_zoom(win, 0, reset=True), "Ctrl+0", parent=win)

    m.addSeparator()
    sort_menu = m.addMenu("Sort by")
    sort_group = QActionGroup(win)
    sort_group.setExclusive(True)
    for label, sc, col, checked in [
        ("Name", "Ctrl+1", 0, True),
        ("Path", "Ctrl+2", 1, False),
        ("Size", "Ctrl+3", 4, False),
        ("Type", "Ctrl+5", 2, False),
        ("Date Modified", "Ctrl+6", 3, False),
    ]:
        act = _add_action(
            sort_menu, label, lambda _c=False, c=col: _set_sort(win, col=c),
            sc, checkable=True, checked=checked, parent=win,
        )
        sort_group.addAction(act)
    sort_menu.addSeparator()
    order_group = QActionGroup(win)
    order_group.setExclusive(True)
    for label, order, checked in [("Ascending", Qt.AscendingOrder, True), ("Descending", Qt.DescendingOrder, False)]:
        act = _add_action(
            sort_menu, label, lambda _c=False, o=order: _set_sort(win, order=o),
            checkable=True, checked=checked, parent=win,
        )
        order_group.addAction(act)

    goto = m.addMenu("Go To")
    _add_action(goto, "Home", lambda _c=False: _go_home(win), "Alt+Home", parent=win)
    _add_action(m, "Refresh", lambda _c=False: _refresh(win), "F5", parent=win)

    m.addSeparator()
    ontop = m.addMenu("On Top")
    top_group = QActionGroup(win)
    top_group.setExclusive(True)
    for label, mode, checked in [("Never", "never", True), ("Always", "always", False), ("While Searching", "searching", False)]:
        act = _add_action(
            ontop, label, lambda _c=False, md=mode: _set_on_top(win, md),
            checkable=True, checked=checked, parent=win,
        )
        top_group.addAction(act)


def _build_search_menu(win):
    m = win.menubar.addMenu("Search")
    win.actionMatch_Case.setShortcut("Ctrl+I")
    win.actionMatch_Whole_Word.setShortcut("Ctrl+B")
    win.actionMatch_Path.setShortcut("Ctrl+U")
    win.actionMatch_Diacritics = QAction("Match Diacritics", win, checkable=True)
    win.actionMatch_Diacritics.setShortcut("Ctrl+M")
    win.actionEnable_Regex.setCheckable(True)
    win.actionEnable_Regex.setShortcut("Ctrl+R")

    m.addAction(win.actionMatch_Case)
    m.addAction(win.actionMatch_Whole_Word)
    m.addAction(win.actionMatch_Path)
    m.addAction(win.actionMatch_Diacritics)
    m.addSeparator()
    m.addAction(win.actionEnable_Regex)
    _add_action(m, "Advanced Search...", lambda _c=False: win.showadvsearchdig(True), parent=win)
    m.addSeparator()
    _add_action(m, "Add to Filters...", lambda _c=False: win.showadvsearchdig(True), parent=win)
    _add_action(m, "Organize Filters...", lambda _c=False: win.showadvsearchdig(True), "Ctrl+Shift+F", parent=win)
    m.addSeparator()

    type_group = QActionGroup(win)
    type_group.setExclusive(True)
    for act in [
        win.actionEverything,
        win.actionAudio,
        win.actionCompressed,
        win.actionDocument,
        win.actionExecutable,
        win.actionFolder,
        win.actionPicture,
        win.actionVideo,
    ]:
        type_group.addAction(act)
        m.addAction(act)


def _build_bookmarks_menu(win):
    win.menuBookmarks = win.menubar.addMenu("Bookmarks")
    _refresh_bookmarks_menu(win)


def _refresh_bookmarks_menu(win):
    m = win.menuBookmarks
    m.clear()
    _add_action(m, "Add to Bookmarks...", lambda _c=False: _add_bookmark(win), "Ctrl+D", parent=win)
    _add_action(m, "Organize Bookmarks...", lambda _c=False: _organize_bookmarks(win), "Ctrl+Shift+B", parent=win)
    if win._bookmarks:
        m.addSeparator()
        for bm in win._bookmarks:
            label = bm.get("name") or bm.get("query") or "(empty)"
            _add_action(m, label, lambda _c=False, q=bm.get("query", ""): _apply_bookmark(win, q), parent=win)


def _build_tools_menu(win):
    m = win.menubar.addMenu("Tools")
    _add_action(m, "Connect to ETP Server...", lambda _c=False: win.stackedWidget.setCurrentIndex(1), parent=win)
    _add_action(m, "Disconnect from ETP Server", lambda _c=False: _go_home(win), enabled=False, parent=win)
    _add_action(m, "File List Editor...", lambda _c=False: _open_file_list(win), parent=win)
    m.addSeparator()
    _add_action(m, "Options...", lambda _c=False: win.stackedWidget.setCurrentIndex(1), "Ctrl+P", parent=win)


def _build_help_menu(win):
    m = win.menubar.addMenu("Help")
    _add_action(
        m, "Deep Search Help",
        lambda _c=False: QtWidgets.QMessageBox.information(
            win, "Deep Search Help",
            "Type a filename and press Enter to search.\nUse Search menu options (Match Case, Whole Word, Regex) or F7 for Advanced Search."
        ),
        "F1", parent=win,
    )
    _add_action(
        m, "Search Syntax",
        lambda _c=False: QtWidgets.QMessageBox.information(
            win, "Search Syntax",
            "• Substring match by default\n• Enable Match Case (Ctrl+I), Whole Word (Ctrl+B), Match Path (Ctrl+U), or Regex (Ctrl+R) under Search."
        ),
        parent=win,
    )
    _add_action(
        m, "Regex Syntax",
        lambda _c=False: QtWidgets.QMessageBox.information(
            win, "Regex Syntax",
            "When Enable Regex (Ctrl+R) is checked, standard Python/SQL regex patterns like ^report.*\\.pdf$ are supported."
        ),
        parent=win,
    )
    _add_action(
        m, "Command Line Options",
        lambda _c=False: QtWidgets.QMessageBox.information(
            win, "Command Line Options",
            "Environment variables:\nDB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, INDEX_DIR, LOG_DIR, WATCH_DIRS"
        ),
        parent=win,
    )
    m.addSeparator()
    _add_action(
        m, "About Deep Search...",
        lambda _c=False: QtWidgets.QMessageBox.about(
            win, "About Deep Search",
            "Deep Search\nFast local & Dockerized file and document search powered by MySQL, Whoosh, and PySide6."
        ),
        "Ctrl+F1", parent=win,
    )


# --- Action Implementations ---

def _new_window(win):
    cls = type(win)
    new_win = cls()
    new_win.show()
    win._child_windows = getattr(win, "_child_windows", [])
    win._child_windows.append(new_win)


def _open_file_list(win):
    path, _ = QtWidgets.QFileDialog.getOpenFileName(win, "Open File List", "", "CSV / JSON (*.csv *.json)")
    if not path:
        return
    rows = []
    try:
        if path.lower().endswith(".json"):
            with open(path, "r", encoding="utf-8") as f:
                rows = json.load(f)
        else:
            with open(path, "r", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
        win.data = rows
        win.update_table()
        win._active_file_list = path
        win.actionCloseFileList.setEnabled(True)
        win.processlabel.setText(f"Loaded file list: {os.path.basename(path)} ({len(rows)} entries)")
    except Exception as exc:
        QtWidgets.QMessageBox.warning(win, "Open File List Error", str(exc))


def _close_file_list(win):
    win._active_file_list = None
    win.actionCloseFileList.setEnabled(False)
    _go_home(win)


def _export_results(win):
    if not getattr(win, "data", None):
        QtWidgets.QMessageBox.information(win, "Export", "No results to export.")
        return
    path, _ = QtWidgets.QFileDialog.getSaveFileName(win, "Export Results", "deepsearch_export.csv", "CSV (*.csv);;JSON (*.json)")
    if not path:
        return
    try:
        if path.lower().endswith(".json"):
            with open(path, "w", encoding="utf-8") as f:
                json.dump(win.data, f, indent=2, default=str)
        else:
            keys = ["name", "path", "type", "modification_time", "size"]
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                for row in win.data:
                    writer.writerow({k: row.get(k, "") for k in keys})
        win.processlabel.setText(f"Exported {len(win.data)} results to {os.path.basename(path)}")
    except Exception as exc:
        QtWidgets.QMessageBox.warning(win, "Export Error", str(exc))


def _copy_selection(win, col=None):
    row = win.tableWidget.currentRow()
    if row < 0:
        win.lineeditsearch.copy()
        return
    target_col = 1 if col is None else col
    item = win.tableWidget.item(row, target_col)
    if item:
        QtWidgets.QApplication.clipboard().setText(item.text())
        win.processlabel.setText(f"Copied: {item.text()}")


def _transfer_selected(win, move=False):
    row = win.tableWidget.currentRow()
    if row < 0:
        QtWidgets.QMessageBox.information(win, "Selection", "Select a file row first.")
        return
    item = win.tableWidget.item(row, 1)
    src = item.text() if item else ""
    if not src or not os.path.exists(src):
        QtWidgets.QMessageBox.warning(win, "File Missing", f"Source file does not exist:\n{src}")
        return
    dest_dir = QtWidgets.QFileDialog.getExistingDirectory(win, "Move to Folder" if move else "Copy to Folder")
    if not dest_dir:
        return
    try:
        dest = os.path.join(dest_dir, os.path.basename(src))
        if move:
            shutil.move(src, dest)
        else:
            shutil.copy2(src, dest)
        win.processlabel.setText(f"{'Moved' if move else 'Copied'} to {dest}")
    except Exception as exc:
        QtWidgets.QMessageBox.warning(win, "Transfer Error", str(exc))


def _invert_selection(win):
    sel_model = win.tableWidget.selectionModel()
    for r in range(win.tableWidget.rowCount()):
        idx = win.tableWidget.model().index(r, 0)
        sel_model.select(idx, QtCore.QItemSelectionModel.Toggle | QtCore.QItemSelectionModel.Rows)


def _toggle_preview(win, checked):
    if hasattr(win, "preview_pane"):
        win.preview_pane.setVisible(checked)


def _adjust_zoom(win, delta, reset=False):
    win._zoom_level = 0 if reset else max(-4, min(8, win._zoom_level + delta))
    font = win.tableWidget.font()
    font.setPointSize(max(8, 10 + win._zoom_level))
    win.tableWidget.setFont(font)
    win.tableWidget.verticalHeader().setDefaultSectionSize(max(24, 38 + win._zoom_level * 3))


def _set_sort(win, col=None, order=None):
    if col is not None:
        win._sort_col = col
    if order is not None:
        win._sort_order = order
    win.tableWidget.sortItems(win._sort_col, win._sort_order)


def _go_home(win):
    win.lineeditsearch.clear()
    win.actionEverything.setChecked(True)
    _refresh(win)


def _refresh(win):
    from main import fetch_all_files

    win.data = fetch_all_files() or []
    win.update_table()
    win.processlabel.setText(f"Refreshed • {len(win.data)} files loaded")


def _set_on_top(win, mode):
    win.setWindowFlag(Qt.WindowStaysOnTopHint, mode == "always")
    win.show()


def _load_bookmarks():
    try:
        if os.path.exists(BOOKMARKS_FILE):
            with open(BOOKMARKS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return []


def _save_bookmarks(bookmarks):
    try:
        with open(BOOKMARKS_FILE, "w", encoding="utf-8") as f:
            json.dump(bookmarks, f, indent=2)
    except Exception:
        pass


def _add_bookmark(win):
    query = win.lineeditsearch.text().strip()
    name, ok = QtWidgets.QInputDialog.getText(win, "Add Bookmark", "Bookmark name:", text=query or "My Search")
    if ok and name.strip():
        win._bookmarks.append({"name": name.strip(), "query": query})
        _save_bookmarks(win._bookmarks)
        _refresh_bookmarks_menu(win)


def _organize_bookmarks(win):
    if not win._bookmarks:
        QtWidgets.QMessageBox.information(win, "Bookmarks", "No bookmarks saved yet.")
        return
    names = [b.get("name", "") for b in win._bookmarks]
    choice, ok = QtWidgets.QInputDialog.getItem(win, "Remove Bookmark", "Select bookmark to delete:", names, 0, False)
    if ok and choice:
        win._bookmarks = [b for b in win._bookmarks if b.get("name") != choice]
        _save_bookmarks(win._bookmarks)
        _refresh_bookmarks_menu(win)


def _apply_bookmark(win, query):
    win.lineeditsearch.setText(query)
    if query:
        win.Search()
    else:
        _go_home(win)
