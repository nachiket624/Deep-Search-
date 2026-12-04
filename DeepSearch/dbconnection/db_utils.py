"""SQLite database utilities for Deep Search file metadata storage."""

from datetime import datetime
import logging
import os
import sqlite3

HOME_DIR = os.path.expanduser("~")
_base_data_dir = os.getenv("APPDATA") or os.path.join(HOME_DIR, ".local", "share")
DATA_DIR = os.getenv("DEEPSEARCH_DATA_DIR") or os.path.join(_base_data_dir, "NexaTech", "Deep Search")
LOG_DIR = os.getenv("LOG_DIR") or DATA_DIR

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

DB_PATH = os.getenv("DEEPSEARCH_DB_PATH") or os.path.join(DATA_DIR, "deepsearch.db")
LOG_FILE = os.path.join(LOG_DIR, "deepsearchapp.log")
MAX_LOG_SIZE_MB = 5

if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > MAX_LOG_SIZE_MB * 1024 * 1024:
    os.remove(LOG_FILE)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

ALLOWED_EXTENSIONS = {
    "",
    ".mp3", ".wav", ".flac", ".aac", ".ogg", ".wma", ".m4a", ".alac",
    ".doc", ".docx", ".pdf", ".txt", ".xlsx", ".xls", ".ppt", ".pptx", ".odt", ".rtf",
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".svg", ".webp",
    ".mp4", ".mkv", ".mov", ".avi", ".flv", ".wmv", ".webm", ".mpeg",
    ".exe", ".bat", ".sh", ".app", ".msi",
    ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso",
}


class _DictCursor:
    """Wrapper around sqlite3.Cursor that optionally returns dict rows."""

    def __init__(self, cursor, dictionary=False):
        self._cursor = cursor
        self._dictionary = dictionary

    def execute(self, sql, params=()):
        return self._cursor.execute(sql, params)

    def fetchall(self):
        rows = self._cursor.fetchall()
        if self._dictionary:
            return [dict(r) for r in rows]
        return [tuple(r) for r in rows]

    def fetchone(self):
        row = self._cursor.fetchone()
        if row is None:
            return None
        return dict(row) if self._dictionary else tuple(row)

    def close(self):
        self._cursor.close()


class SQLiteConnection:
    """Thin wrapper over sqlite3.Connection supporting cursor(dictionary=True)."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def cursor(self, dictionary=False):
        return _DictCursor(self._conn.cursor(), dictionary=dictionary)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def get_db_connection(use_database=True):
    """Return a SQLite connection configured with WAL mode and Row factory."""
    try:
        db_dir = os.path.dirname(os.path.abspath(DB_PATH))
        os.makedirs(db_dir, exist_ok=True)
        conn = sqlite3.connect(DB_PATH, timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return SQLiteConnection(conn)
    except sqlite3.Error as err:
        logging.error(f"SQLite Connection Error: {err}")
        return None


def create_database_if_not_exists():
    """Ensure the SQLite database file directory exists and initialize schema."""
    create_table()


def create_table():
    """Create the files metadata table and B-tree indexes if they do not exist."""
    conn = get_db_connection()
    if conn is None:
        return
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                path TEXT UNIQUE NOT NULL,
                type TEXT,
                modification_time TEXT,
                size INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_name ON files(name COLLATE NOCASE)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_type ON files(type)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_files_mtime ON files(modification_time)")
        conn.commit()
        cursor.close()
    finally:
        conn.close()


def formatdate(filedatetime):
    """Format a POSIX timestamp into YYYY-MM-DD HH:MM:SS."""
    return datetime.fromtimestamp(filedatetime).strftime("%Y-%m-%d %H:%M:%S")
