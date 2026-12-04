"""Unified Whoosh index manager for all supported document types."""

import logging
import os
import sys
import threading
from typing import Optional

from whoosh.fields import ID, STORED, TEXT, Schema
from whoosh.index import create_in, exists_in, open_dir

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

from core.extractors import (  # noqa: E402
    SUPPORTED_DOC_EXTENSIONS,
    extract_text,
    get_category,
)
from dbconnection.db_utils import get_db_connection  # noqa: E402

logger = logging.getLogger(__name__)

PREVIEW_MAX_CHARS = 1000

DOCUMENT_SCHEMA = Schema(
    filename=TEXT(stored=True),
    filepath=ID(stored=True, unique=True),
    filetype=ID(stored=True),
    category=ID(stored=True),
    content=TEXT(stored=False),
    content_preview=STORED,
)


def get_default_index_dir() -> str:
    """Return the unified Whoosh index directory path."""
    index_root = os.getenv("INDEX_DIR", os.path.join(parent_dir, "indexfiles"))
    return os.path.abspath(os.path.join(index_root, "documents_index"))


def get_excluded_dirs(index_dir: Optional[str] = None) -> list[str]:
    """Return normalized lowercase directory prefixes excluded from indexing."""
    user_profile = os.environ.get("USERPROFILE", os.path.expanduser("~"))
    appdata_path = os.path.join(user_profile, "AppData")
    candidates = [
        os.environ.get("ProgramFiles", r"C:\Program Files"),
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
        r"C:\Windows",
        r"C:\PerfLogs",
        index_dir or get_default_index_dir(),
        appdata_path,
    ]
    return [os.path.abspath(os.path.normpath(d)).lower() for d in candidates if d]


def is_excluded_path(path: str, index_dir: Optional[str] = None) -> bool:
    """Check whether a file path falls under an excluded system or index directory."""
    norm_path = os.path.abspath(os.path.normpath(path)).lower()
    return any(norm_path.startswith(ex) for ex in get_excluded_dirs(index_dir))


class DocumentIndexManager:
    """Thread-safe manager for the unified Whoosh document index."""

    def __init__(self, index_dir: Optional[str] = None):
        self.index_dir = index_dir or get_default_index_dir()
        self._write_lock = threading.Lock()

    def open_or_create_index(self):
        """Open the existing Whoosh index or create it if absent."""
        if os.path.exists(self.index_dir) and exists_in(self.index_dir):
            return open_dir(self.index_dir)
        os.makedirs(self.index_dir, exist_ok=True)
        return create_in(self.index_dir, DOCUMENT_SCHEMA)

    @staticmethod
    def _is_supported(filepath: str) -> bool:
        ext = os.path.splitext(filepath)[1].lower()
        return ext in SUPPORTED_DOC_EXTENSIONS

    def _upsert_document(self, writer, filepath: str) -> bool:
        """Extract text and upsert a single document into an open Whoosh writer."""
        if not self._is_supported(filepath) or is_excluded_path(filepath, self.index_dir):
            return False
        if not os.path.isfile(filepath):
            return False

        content = extract_text(filepath)
        ext = os.path.splitext(filepath)[1].lower()
        writer.update_document(
            filename=os.path.basename(filepath),
            filepath=filepath,
            filetype=ext,
            category=get_category(filepath),
            content=content,
            content_preview=content[:PREVIEW_MAX_CHARS],
        )
        return True

    def add_or_update_file(self, filepath: str) -> bool:
        """Add or update a single supported document in the unified index."""
        if not self._is_supported(filepath) or is_excluded_path(filepath, self.index_dir):
            return False
        with self._write_lock:
            ix = self.open_or_create_index()
            writer = ix.writer()
            try:
                updated = self._upsert_document(writer, filepath)
                writer.commit()
                return updated
            except Exception:
                writer.cancel()
                logger.exception("Failed to index file: %s", filepath)
                return False

    def remove_file(self, filepath: str) -> bool:
        """Remove a document from the unified index by its filepath."""
        with self._write_lock:
            if not (os.path.exists(self.index_dir) and exists_in(self.index_dir)):
                return False
            ix = open_dir(self.index_dir)
            writer = ix.writer()
            try:
                writer.delete_by_term("filepath", filepath)
                writer.commit()
                return True
            except Exception:
                writer.cancel()
                logger.exception("Failed to remove file from index: %s", filepath)
                return False

    def sync_from_mysql(self) -> int:
        """Synchronize all supported documents from MySQL into the unified index."""
        conn = get_db_connection(use_database=True)
        if conn is None:
            logger.error("Cannot sync Whoosh index: MySQL connection unavailable.")
            return 0

        try:
            cursor = conn.cursor()
            placeholders = ", ".join(["%s"] * len(SUPPORTED_DOC_EXTENSIONS))
            cursor.execute(
                f"SELECT path FROM files WHERE type IN ({placeholders})",
                tuple(sorted(SUPPORTED_DOC_EXTENSIONS)),
            )
            db_paths = {row[0] for row in cursor.fetchall()}
            cursor.close()
        finally:
            conn.close()

        indexed_count = 0
        with self._write_lock:
            ix = self.open_or_create_index()
            with ix.searcher() as searcher:
                existing_paths = {doc["filepath"] for doc in searcher.all_documents()}

            writer = ix.writer()
            try:
                for stale_path in existing_paths - db_paths:
                    writer.delete_by_term("filepath", stale_path)

                for path in db_paths:
                    if not os.path.exists(path):
                        writer.delete_by_term("filepath", path)
                        continue
                    if self._upsert_document(writer, path):
                        indexed_count += 1

                writer.commit()
            except Exception:
                writer.cancel()
                logger.exception("Failed during MySQL-to-Whoosh sync.")
                return 0

        return indexed_count


_default_manager = DocumentIndexManager()


def index_all_documents() -> int:
    """Sync all supported document types from MySQL into the unified index."""
    return _default_manager.sync_from_mysql()


def add_document_to_index(filepath: str) -> bool:
    return _default_manager.add_or_update_file(filepath)


def update_document_in_index(filepath: str) -> bool:
    return _default_manager.add_or_update_file(filepath)


def remove_document_from_index(filepath: str) -> bool:
    return _default_manager.remove_file(filepath)
