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
    win._on_top_mode = "never"
    win._active_file_list = None
    win._custom_db_path = None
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
    _add_action(
        m, "Filters", lambda checked=False: _toggle_filter_bar(win, checked),
        checkable=True, checked=True, parent=win,
    )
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
    for label, sc, row_h, font_pt, checked in [
        ("Extra Large Thumbnails", "Ctrl+Shift+1", 72, 12, False),
        ("Large Thumbnails", "Ctrl+Shift+2", 56, 11, False),
        ("Medium Thumbnails", "Ctrl+Shift+3", 46, 10, False),
        ("Details", "Ctrl+Shift+6", 38, 10, True),
    ]:
        act = _add_action(
            m, label, lambda _c=False, h=row_h, pt=font_pt: _set_view_density(win, h, pt),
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
    _add_action(m, "Spotlight Search... (Ctrl+Space x2)", lambda _c=False: win.show_spotlight(), "Ctrl+K", parent=win)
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
            _add_action(
                m, label,
                lambda _c=False, b=bm: _apply_bookmark(win, b.get("query", ""), b.get("category", "Everything")),
                parent=win,
            )


def _build_tools_menu(win):
    m = win.menubar.addMenu("Tools")
    _add_action(m, "Connect to Database...", lambda _c=False: _connect_database(win), parent=win)
    win.actionDisconnectDb = _add_action(
        m, "Reset to Default Database", lambda _c=False: _disconnect_database(win), enabled=False, parent=win
    )
    _add_action(m, "File List Editor...", lambda _c=False: _open_file_list_editor(win), parent=win)
    m.addSeparator()
    _add_action(m, "Options...", lambda _c=False: win.stackedWidget.setCurrentIndex(1), "Ctrl+P", parent=win)


def _build_help_menu(win):
    m = win.menubar.addMenu("Help")
    _add_action(
        m, "Deep Search Help",
        lambda _c=False: QtWidgets.QMessageBox.information(
            win, "Deep Search Help",
            "Type a filename and press Enter to search.\n"
            "Use the inline filter pills or Search menu (Match Case, Whole Word, Regex), or press F7 for Advanced Search."
        ),
        "F1", parent=win,
    )
    _add_action(
        m, "Search Syntax",
        lambda _c=False: QtWidgets.QMessageBox.information(
            win, "Search Syntax",
            "• Substring match by default\n"
            "• Toggle Match Case (Ctrl+I), Whole Word (Ctrl+B), Match Path (Ctrl+U), or Regex (Ctrl+R) in Search or the filter bar."
        ),
        parent=win,
    )
    _add_action(
        m, "Regex Syntax",
        lambda _c=False: QtWidgets.QMessageBox.information(
            win, "Regex Syntax",
            "When Enable Regex (Ctrl+R) is checked, standard Python regex patterns like ^report.*\\.pdf$ are supported."
        ),
        parent=win,
    )
    _add_action(
        m, "Command Line Options",
        lambda _c=False: QtWidgets.QMessageBox.information(
            win, "Command Line Options",
            "Environment variables:\n"
            "DEEPSEARCH_DB_PATH, WATCH_DIRS, WATCH_POLLING, LOG_DIR, INDEX_DIR, APP_MODE"
        ),
        parent=win,
    )
    m.addSeparator()
    _add_action(
        m, "About Deep Search...",
        lambda _c=False: QtWidgets.QMessageBox.about(
            win, "About Deep Search",
            "Deep Search\nFast local & Dockerized file metadata search powered by SQLite (WAL) and PySide6."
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


def _toggle_filter_bar(win, checked):
    if hasattr(win, "filter_bar_widget"):
        win.filter_bar_widget.setVisible(checked)


def _toggle_preview(win, checked):
    if hasattr(win, "preview_pane"):
        win.preview_pane.setVisible(checked)
        if checked:
            win._update_preview_pane()


def _set_view_density(win, row_height, font_pt):
    font = win.tableWidget.font()
    font.setPointSize(font_pt)
    win.tableWidget.setFont(font)
    win.tableWidget.verticalHeader().setDefaultSectionSize(row_height)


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
    win._on_top_mode = mode
    stay = mode == "always" or (mode == "searching" and bool(win.lineeditsearch.text().strip()))
    win.setWindowFlag(Qt.WindowStaysOnTopHint, stay)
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


def _active_category(win) -> str:
    for act in [
        win.actionEverything, win.actionAudio, win.actionCompressed,
        win.actionDocument, win.actionExecutable, win.actionFolder,
        win.actionPicture, win.actionVideo,
    ]:
        if act.isChecked():
            return act.text()
    return "Everything"


def _add_bookmark(win):
    query = win.lineeditsearch.text().strip()
    cat = _active_category(win)
    default_name = f"{cat}: {query}" if query else cat
    name, ok = QtWidgets.QInputDialog.getText(win, "Add Bookmark", "Bookmark name:", text=default_name)
    if ok and name.strip():
        win._bookmarks.append({"name": name.strip(), "query": query, "category": cat})
        _save_bookmarks(win._bookmarks)
        _refresh_bookmarks_menu(win)
        win.processlabel.setText(f"Bookmark saved: {name.strip()}")


def _organize_bookmarks(win):
    dlg = QtWidgets.QDialog(win)
    dlg.setWindowTitle("Organize Bookmarks")
    dlg.resize(420, 320)
    layout = QtWidgets.QVBoxLayout(dlg)
    list_widget = QtWidgets.QListWidget(dlg)
    for bm in win._bookmarks:
        cat = bm.get("category", "Everything")
        q = bm.get("query", "")
        list_widget.addItem(f"{bm.get('name', '')}  [{cat} | '{q}']")
    layout.addWidget(list_widget)

    btns = QtWidgets.QHBoxLayout()
    open_btn = QtWidgets.QPushButton("Open", dlg)
    del_btn = QtWidgets.QPushButton("Delete", dlg)
    close_btn = QtWidgets.QPushButton("Close", dlg)
    btns.addWidget(open_btn)
    btns.addWidget(del_btn)
    btns.addStretch(1)
    btns.addWidget(close_btn)
    layout.addLayout(btns)

    def _open_selected():
        row = list_widget.currentRow()
        if 0 <= row < len(win._bookmarks):
            bm = win._bookmarks[row]
            _apply_bookmark(win, bm.get("query", ""), bm.get("category", "Everything"))
            dlg.accept()

    def _delete_selected():
        row = list_widget.currentRow()
        if 0 <= row < len(win._bookmarks):
            win._bookmarks.pop(row)
            list_widget.takeItem(row)
            _save_bookmarks(win._bookmarks)
            _refresh_bookmarks_menu(win)

    open_btn.clicked.connect(_open_selected)
    del_btn.clicked.connect(_delete_selected)
    close_btn.clicked.connect(dlg.close)
    dlg.exec()


def _apply_bookmark(win, query, category="Everything"):
    win.lineeditsearch.setText(query)
    for act in [
        win.actionEverything, win.actionAudio, win.actionCompressed,
        win.actionDocument, win.actionExecutable, win.actionFolder,
        win.actionPicture, win.actionVideo,
    ]:
        if act.text() == category:
            act.setChecked(True)
            break
    win.Search()


def _connect_database(win):
    import dbconnection.db_utils as db_utils

    path, _ = QtWidgets.QFileDialog.getOpenFileName(
        win, "Select SQLite Database", os.path.dirname(db_utils.DB_PATH), "SQLite DB (*.db *.sqlite *.sqlite3)"
    )
    if not path:
        return
    win._default_db_path = getattr(win, "_default_db_path", db_utils.DB_PATH)
    db_utils.DB_PATH = path
    db_utils.create_table()
    win.actionDisconnectDb.setEnabled(True)
    _refresh(win)
    win.processlabel.setText(f"Connected to DB: {os.path.basename(path)}")


def _disconnect_database(win):
    import dbconnection.db_utils as db_utils

    if getattr(win, "_default_db_path", None):
        db_utils.DB_PATH = win._default_db_path
    win.actionDisconnectDb.setEnabled(False)
    _refresh(win)
    win.processlabel.setText("Reset to default SQLite database")


def _open_file_list_editor(win):
    dlg = QtWidgets.QDialog(win)
    dlg.setWindowTitle("File List Editor")
    dlg.resize(700, 420)
    layout = QtWidgets.QVBoxLayout(dlg)

    table = QtWidgets.QTableWidget(dlg)
    table.setColumnCount(3)
    table.setHorizontalHeaderLabels(["Name", "Path", "Size"])
    table.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.Stretch)
    rows = list(getattr(win, "data", []) or [])
    table.setRowCount(len(rows))
    for i, r in enumerate(rows):
        table.setItem(i, 0, QtWidgets.QTableWidgetItem(str(r.get("name", ""))))
        table.setItem(i, 1, QtWidgets.QTableWidgetItem(str(r.get("path", ""))))
        table.setItem(i, 2, QtWidgets.QTableWidgetItem(str(r.get("size", ""))))
    layout.addWidget(table)

    btns = QtWidgets.QHBoxLayout()
    add_btn = QtWidgets.QPushButton("Add File...", dlg)
    rem_btn = QtWidgets.QPushButton("Remove Selected", dlg)
    export_btn = QtWidgets.QPushButton("Export...", dlg)
    close_btn = QtWidgets.QPushButton("Close", dlg)
    btns.addWidget(add_btn)
    btns.addWidget(rem_btn)
    btns.addWidget(export_btn)
    btns.addStretch(1)
    btns.addWidget(close_btn)
    layout.addLayout(btns)

    def _add_file():
        fpath, _ = QtWidgets.QFileDialog.getOpenFileName(dlg, "Add File to List")
        if not fpath:
            return
        idx = table.rowCount()
        table.insertRow(idx)
        table.setItem(idx, 0, QtWidgets.QTableWidgetItem(os.path.basename(fpath)))
        table.setItem(idx, 1, QtWidgets.QTableWidgetItem(fpath))
        table.setItem(idx, 2, QtWidgets.QTableWidgetItem(str(os.path.getsize(fpath))))

    def _remove_row():
        r = table.currentRow()
        if r >= 0:
            table.removeRow(r)

    def _export_editor():
        out_path, _ = QtWidgets.QFileDialog.getSaveFileName(dlg, "Save File List", "filelist.csv", "CSV (*.csv);;JSON (*.json)")
        if not out_path:
            return
        items = [
            {
                "name": table.item(r, 0).text() if table.item(r, 0) else "",
                "path": table.item(r, 1).text() if table.item(r, 1) else "",
                "size": table.item(r, 2).text() if table.item(r, 2) else "",
            }
            for r in range(table.rowCount())
        ]
        if out_path.lower().endswith(".json"):
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(items, f, indent=2)
        else:
            with open(out_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["name", "path", "size"])
                w.writeheader()
                w.writerows(items)

    add_btn.clicked.connect(_add_file)
    rem_btn.clicked.connect(_remove_row)
    export_btn.clicked.connect(_export_editor)
    close_btn.clicked.connect(dlg.close)
    dlg.exec()
