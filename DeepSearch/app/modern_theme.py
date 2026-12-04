"""Modern dark & light QSS themes for Deep Search."""

DARK_QSS = """
QMainWindow, QDialog, QWidget#Mainpage, QWidget#Settings {
    background-color: #0f172a;
    color: #f1f5f9;
    font-family: "Inter", "Segoe UI", "Ubuntu", "Cantarell", sans-serif;
    font-size: 13px;
}

QMenuBar {
    background-color: #0b1120;
    color: #cbd5e1;
    border-bottom: 1px solid #1e293b;
    padding: 4px 8px;
}

QMenuBar::item {
    background: transparent;
    padding: 6px 12px;
    border-radius: 6px;
}

QMenuBar::item:selected {
    background-color: #1e293b;
    color: #ffffff;
}

QMenu {
    background-color: #1e293b;
    color: #f1f5f9;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 6px;
}

QMenu::item {
    padding: 7px 24px 7px 14px;
    border-radius: 5px;
}

QMenu::item:selected {
    background-color: #6366f1;
    color: #ffffff;
}

QMenu::separator {
    height: 1px;
    background: #334155;
    margin: 4px 8px;
}

QLineEdit, QDateEdit, QSpinBox, QComboBox {
    background-color: #1e293b;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 8px 12px;
    selection-background-color: #6366f1;
}

QLineEdit:focus, QDateEdit:focus, QSpinBox:focus, QComboBox:focus {
    border: 1.5px solid #818cf8;
    background-color: #1e293b;
}

QLineEdit#lineeditsearch {
    background-color: #1e293b;
    border: 1.5px solid #334155;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 14px;
    color: #f8fafc;
}

QLineEdit#lineeditsearch:focus {
    border: 1.5px solid #6366f1;
}

QPushButton {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #334155;
    border-color: #475569;
    color: #ffffff;
}

QPushButton:pressed {
    background-color: #475569;
}

QPushButton#btndbconnct, QPushButton#digadvsearchbtn, QPushButton#serchphrasebtn {
    background-color: #6366f1;
    color: #ffffff;
    border: 1px solid #6366f1;
}

QPushButton#btndbconnct:hover, QPushButton#digadvsearchbtn:hover, QPushButton#serchphrasebtn:hover {
    background-color: #4f46e5;
    border-color: #4f46e5;
}

QPushButton#advsearchbtn {
    background-color: #1e293b;
    border: 1.5px solid #334155;
    border-radius: 10px;
    padding: 10px 16px;
    color: #e2e8f0;
}

QPushButton#advsearchbtn:hover {
    background-color: #334155;
    border-color: #6366f1;
    color: #ffffff;
}

QTableWidget {
    background-color: #0f172a;
    alternate-background-color: #162032;
    color: #e2e8f0;
    border: 1px solid #1e293b;
    border-radius: 10px;
    gridline-color: transparent;
    selection-background-color: rgba(99, 102, 241, 0.28);
    selection-color: #ffffff;
    outline: none;
}

QTableWidget::item {
    padding: 6px 10px;
    border-bottom: 1px solid #1e293b;
}

QTableWidget::item:hover {
    background-color: rgba(148, 163, 184, 0.10);
}

QHeaderView::section {
    background-color: #1e293b;
    color: #94a3b8;
    font-weight: 700;
    font-size: 12px;
    padding: 10px 10px;
    border: none;
    border-bottom: 1px solid #334155;
    border-right: 1px solid #0f172a;
}

QFrame {
    border-radius: 10px;
}

QLabel {
    color: #cbd5e1;
}

QLabel#processlabel {
    color: #94a3b8;
    font-size: 12px;
    padding: 4px 2px;
}

QCheckBox {
    spacing: 8px;
    color: #cbd5e1;
}

QScrollBar:vertical {
    background: #0f172a;
    width: 10px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background: #334155;
    min-height: 30px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #475569;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""

LIGHT_QSS = """
QMainWindow, QDialog, QWidget#Mainpage, QWidget#Settings {
    background-color: #f8fafc;
    color: #0f172a;
    font-family: "Inter", "Segoe UI", "Ubuntu", "Cantarell", sans-serif;
    font-size: 13px;
}

QMenuBar {
    background-color: #ffffff;
    color: #334155;
    border-bottom: 1px solid #e2e8f0;
    padding: 4px 8px;
}

QMenuBar::item {
    background: transparent;
    padding: 6px 12px;
    border-radius: 6px;
}

QMenuBar::item:selected {
    background-color: #f1f5f9;
    color: #0f172a;
}

QMenu {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 6px;
}

QMenu::item {
    padding: 7px 24px 7px 14px;
    border-radius: 5px;
}

QMenu::item:selected {
    background-color: #6366f1;
    color: #ffffff;
}

QLineEdit, QDateEdit, QSpinBox, QComboBox {
    background-color: #ffffff;
    color: #0f172a;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px 12px;
    selection-background-color: #6366f1;
}

QLineEdit:focus, QDateEdit:focus, QSpinBox:focus, QComboBox:focus {
    border: 1.5px solid #6366f1;
}

QLineEdit#lineeditsearch {
    background-color: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 14px;
}

QLineEdit#lineeditsearch:focus {
    border: 1.5px solid #6366f1;
}

QPushButton {
    background-color: #ffffff;
    color: #1e293b;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #f1f5f9;
}

QPushButton#btndbconnct, QPushButton#digadvsearchbtn, QPushButton#serchphrasebtn {
    background-color: #6366f1;
    color: #ffffff;
    border: 1px solid #6366f1;
}

QPushButton#btndbconnct:hover, QPushButton#digadvsearchbtn:hover, QPushButton#serchphrasebtn:hover {
    background-color: #4f46e5;
}

QPushButton#advsearchbtn {
    background-color: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-radius: 10px;
    padding: 10px 16px;
}

QPushButton#advsearchbtn:hover {
    border-color: #6366f1;
    background-color: #eef2ff;
}

QTableWidget {
    background-color: #ffffff;
    alternate-background-color: #f8fafc;
    color: #0f172a;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    selection-background-color: rgba(99, 102, 241, 0.16);
    selection-color: #1e1b4b;
    outline: none;
}

QTableWidget::item {
    padding: 6px 10px;
    border-bottom: 1px solid #f1f5f9;
}

QHeaderView::section {
    background-color: #f1f5f9;
    color: #475569;
    font-weight: 700;
    font-size: 12px;
    padding: 10px 10px;
    border: none;
    border-bottom: 1px solid #e2e8f0;
}

QLabel#processlabel {
    color: #64748b;
    font-size: 12px;
    padding: 4px 2px;
}
"""


def apply_modern_theme(app, theme: str = "dark"):
    """Apply the modern dark or light stylesheet to the QApplication."""
    qss = DARK_QSS if theme == "dark" else LIGHT_QSS
    app.setStyleSheet(qss)
