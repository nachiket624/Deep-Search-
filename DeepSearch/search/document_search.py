"""Read-only unified full-text search across all indexed document types."""

import logging
import os
import sys
from typing import Iterable, List, Optional

from whoosh.index import exists_in, open_dir
from whoosh.qparser import MultifieldParser
from whoosh.query import Or, Term

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

from core.index_manager import get_default_index_dir  # noqa: E402
from dbconnection.db_utils import get_db_connection  # noqa: E402

logger = logging.getLogger(__name__)


def _filter_existing_in_db(paths: List[str]) -> set[str]:
    """Return the subset of paths that currently exist in the MySQL files table."""
    if not paths:
        return set()
    conn = get_db_connection(use_database=True)
    if conn is None:
        return set(paths)
    try:
        cursor = conn.cursor()
        placeholders = ", ".join(["%s"] * len(paths))
        cursor.execute(
            f"SELECT path FROM files WHERE path IN ({placeholders})",
            tuple(paths),
        )
        found = {row[0] for row in cursor.fetchall()}
        cursor.close()
        return found
    except Exception:
        logger.exception("Failed verifying search hits against MySQL.")
        return set(paths)
    finally:
        conn.close()


def search_documents(
    query_str: str,
    filetypes: Optional[Iterable[str]] = None,
    limit: int = 20,
    index_dir: Optional[str] = None,
) -> List[List[str]]:
    """Search the unified Whoosh index without opening a write lock."""
    if not query_str or not query_str.strip():
        return []

    target_dir = index_dir or get_default_index_dir()
    if not (os.path.exists(target_dir) and exists_in(target_dir)):
        return []

    try:
        ix = open_dir(target_dir)
        with ix.searcher() as searcher:
            parser = MultifieldParser(["filename", "content"], ix.schema)
            parsed_query = parser.parse(query_str)

            filter_query = None
            if filetypes:
                ext_terms = [Term("filetype", ext.lower()) for ext in filetypes if ext]
                if ext_terms:
                    filter_query = ext_terms[0] if len(ext_terms) == 1 else Or(ext_terms)

            hits = searcher.search(parsed_query, filter=filter_query, limit=limit)
            raw_results = [
                [
                    hit.get("filename", ""),
                    hit.get("filepath", ""),
                    hit.get("content_preview", ""),
                ]
                for hit in hits
            ]
    except Exception:
        logger.exception("Error during unified Whoosh search.")
        return []

    valid_paths = _filter_existing_in_db([r[1] for r in raw_results])
    return [r for r in raw_results if r[1] in valid_paths]
