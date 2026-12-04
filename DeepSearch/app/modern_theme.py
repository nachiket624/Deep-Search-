"""Multi-theme QSS builder for Deep Search."""

THEMES = {
    "midnight_indigo": {
        "label": "Midnight Indigo (Dark)",
        "base_mode": "dark",
        "bg": "#0f172a",
        "surface": "#1e293b",
        "surface_alt": "#162032",
        "menubar": "#0b1120",
        "border": "#334155",
        "text": "#f1f5f9",
        "text_strong": "#ffffff",
        "text_muted": "#94a3b8",
        "accent": "#6366f1",
        "accent_hover": "#4f46e5",
        "accent_focus": "#818cf8",
        "selection_bg": "rgba(99, 102, 241, 0.28)",
        "selection_text": "#ffffff",
        "hover_bg": "rgba(148, 163, 184, 0.10)",
    },
    "light_slate": {
        "label": "Light Slate",
        "base_mode": "light",
        "bg": "#f8fafc",
        "surface": "#ffffff",
        "surface_alt": "#f1f5f9",
        "menubar": "#ffffff",
        "border": "#cbd5e1",
        "text": "#0f172a",
        "text_strong": "#0f172a",
        "text_muted": "#64748b",
        "accent": "#6366f1",
        "accent_hover": "#4f46e5",
        "accent_focus": "#6366f1",
        "selection_bg": "rgba(99, 102, 241, 0.16)",
        "selection_text": "#1e1b4b",
        "hover_bg": "rgba(99, 102, 241, 0.06)",
    },
    "emerald_forest": {
        "label": "Emerald Forest (Dark)",
        "base_mode": "dark",
        "bg": "#091512",
        "surface": "#11241f",
        "surface_alt": "#0d1c18",
        "menubar": "#06100d",
        "border": "#1f3d35",
        "text": "#ecfdf5",
        "text_strong": "#ffffff",
        "text_muted": "#86efac",
        "accent": "#10b981",
        "accent_hover": "#059669",
        "accent_focus": "#34d399",
        "selection_bg": "rgba(16, 185, 129, 0.26)",
        "selection_text": "#ffffff",
        "hover_bg": "rgba(52, 211, 153, 0.10)",
    },
    "sunset_amber": {
        "label": "Sunset Amber (Dark)",
        "base_mode": "dark",
        "bg": "#17120e",
        "surface": "#241c16",
        "surface_alt": "#1d1611",
        "menubar": "#120d0a",
        "border": "#3f3026",
        "text": "#fef3c7",
        "text_strong": "#ffffff",
        "text_muted": "#d6b89c",
        "accent": "#f59e0b",
        "accent_hover": "#d97706",
        "accent_focus": "#fbbf24",
        "selection_bg": "rgba(245, 158, 11, 0.26)",
        "selection_text": "#ffffff",
        "hover_bg": "rgba(251, 191, 36, 0.10)",
    },
    "nordic_frost": {
        "label": "Nordic Frost (Dark)",
        "base_mode": "dark",
        "bg": "#242933",
        "surface": "#2e3440",
        "surface_alt": "#292f3a",
        "menubar": "#1e222a",
        "border": "#434c5e",
        "text": "#eceff4",
        "text_strong": "#ffffff",
        "text_muted": "#9aa5b8",
        "accent": "#5e81ac",
        "accent_hover": "#4c6b94",
        "accent_focus": "#88c0d0",
        "selection_bg": "rgba(136, 192, 208, 0.24)",
        "selection_text": "#ffffff",
        "hover_bg": "rgba(136, 192, 208, 0.10)",
    },
}

DEFAULT_THEME = "midnight_indigo"


def get_available_themes():
    """Return a list of (theme_key, display_label) tuples."""
    return [(key, cfg["label"]) for key, cfg in THEMES.items()]


def build_qss(p: dict) -> str:
    """Build a Qt stylesheet from a theme palette dictionary."""
    return f"""
QMainWindow, QDialog, QWidget#Mainpage, QWidget#Settings {{
    background-color: {p['bg']};
    color: {p['text']};
    font-family: "Inter", "Segoe UI", "Ubuntu", "Cantarell", sans-serif;
    font-size: 13px;
}}

QMenuBar {{
    background-color: {p['menubar']};
    color: {p['text']};
    border-bottom: 1px solid {p['surface']};
    padding: 4px 8px;
}}

QMenuBar::item {{
    background: transparent;
    padding: 6px 12px;
    border-radius: 6px;
}}

QMenuBar::item:selected {{
    background-color: {p['surface']};
    color: {p['text_strong']};
}}

QMenu {{
    background-color: {p['surface']};
    color: {p['text']};
    border: 1px solid {p['border']};
    border-radius: 8px;
    padding: 6px;
}}

QMenu::item {{
    padding: 7px 24px 7px 14px;
    border-radius: 5px;
}}

QMenu::item:selected {{
    background-color: {p['accent']};
    color: #ffffff;
}}

QMenu::separator {{
    height: 1px;
    background: {p['border']};
    margin: 4px 8px;
}}

QLineEdit, QDateEdit, QSpinBox, QComboBox, QTextEdit, QPlainTextEdit, QListWidget {{
    background-color: {p['surface']};
    color: {p['text']};
    border: 1px solid {p['border']};
    border-radius: 8px;
    padding: 8px 12px;
    selection-background-color: {p['accent']};
    selection-color: #ffffff;
}}

QFrame#richPreviewPane {{
    background-color: {p['surface_alt']};
    border: 1px solid {p['border']};
    border-radius: 10px;
}}

QLineEdit:focus, QDateEdit:focus, QSpinBox:focus, QComboBox:focus {{
    border: 1.5px solid {p['accent_focus']};
}}

QLineEdit#lineeditsearch {{
    background-color: {p['surface']};
    border: 1.5px solid {p['border']};
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 14px;
    color: {p['text']};
}}

QLineEdit#lineeditsearch:focus {{
    border: 1.5px solid {p['accent']};
}}

QPushButton {{
    background-color: {p['surface']};
    color: {p['text']};
    border: 1px solid {p['border']};
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
}}

QPushButton:hover {{
    background-color: {p['surface_alt']};
    border-color: {p['accent_focus']};
    color: {p['text_strong']};
}}

QPushButton#btndbconnct, QPushButton#digadvsearchbtn, QPushButton#serchphrasebtn {{
    background-color: {p['accent']};
    color: #ffffff;
    border: 1px solid {p['accent']};
}}

QPushButton#btndbconnct:hover, QPushButton#digadvsearchbtn:hover, QPushButton#serchphrasebtn:hover {{
    background-color: {p['accent_hover']};
    border-color: {p['accent_hover']};
}}

QPushButton#advsearchbtn {{
    background-color: {p['surface']};
    border: 1.5px solid {p['border']};
    border-radius: 10px;
    padding: 10px 16px;
    color: {p['text']};
}}

QPushButton#advsearchbtn:hover {{
    background-color: {p['surface_alt']};
    border-color: {p['accent']};
    color: {p['text_strong']};
}}

QPushButton[filterPill="true"] {{
    background-color: {p['surface']};
    color: {p['text_muted']};
    border: 1px solid {p['border']};
    border-radius: 14px;
    padding: 5px 14px;
    min-width: 26px;
    font-size: 12px;
    font-weight: 500;
}}

QPushButton[filterPill="true"]:hover {{
    border-color: {p['accent_focus']};
    color: {p['text_strong']};
}}

QPushButton[filterPill="true"]:checked {{
    background-color: {p['accent']};
    border-color: {p['accent']};
    color: #ffffff;
    font-weight: 600;
}}

QTableWidget {{
    background-color: {p['bg']};
    alternate-background-color: {p['surface_alt']};
    color: {p['text']};
    border: 1px solid {p['surface']};
    border-radius: 10px;
    gridline-color: transparent;
    selection-background-color: {p['selection_bg']};
    selection-color: {p['selection_text']};
    outline: none;
}}

QTableWidget::item {{
    padding: 6px 10px;
    border-bottom: 1px solid {p['surface']};
}}

QTableWidget::item:hover {{
    background-color: {p['hover_bg']};
}}

QHeaderView::section {{
    background-color: {p['surface']};
    color: {p['text_muted']};
    font-weight: 700;
    font-size: 12px;
    padding: 10px 10px;
    border: none;
    border-bottom: 1px solid {p['border']};
    border-right: 1px solid {p['bg']};
}}

QFrame {{
    border-radius: 10px;
}}

QLabel {{
    color: {p['text']};
}}

QLabel#processlabel {{
    color: {p['text_muted']};
    font-size: 12px;
    padding: 4px 2px;
}}

QCheckBox {{
    spacing: 8px;
    color: {p['text']};
}}

QScrollBar:vertical {{
    background: {p['bg']};
    width: 10px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical {{
    background: {p['border']};
    min-height: 30px;
    border-radius: 5px;
}}

QScrollBar::handle:vertical:hover {{
    background: {p['text_muted']};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QSplitter::handle {{
    background-color: {p['border']};
    width: 4px;
    margin: 2px 3px;
    border-radius: 2px;
}}

QSplitter::handle:hover {{
    background-color: {p['accent']};
}}
"""


def apply_modern_theme(app, theme_key: str = DEFAULT_THEME, qdarktheme_module=None):
    """Apply the selected theme palette to the QApplication."""
    key = theme_key if theme_key in THEMES else DEFAULT_THEME
    palette = THEMES[key]
    if qdarktheme_module is not None:
        qdarktheme_module.setup_theme(palette["base_mode"])
    app.setStyleSheet(build_qss(palette))
    return key
