"""SQLite query builder for Advanced Search dialog."""

import logging
import os
from datetime import datetime
from dbconnection.db_utils import get_db_connection

logging.basicConfig(level=logging.ERROR, format="%(asctime)s - %(levelname)s - %(message)s")


def validate_date(date_str):
    """Validate and convert a YYYY-MM-DD date string to a date object."""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return None


def _glob_escape(text: str) -> str:
    return text.replace("[", "[[]").replace("*", "[*]").replace("?", "[?]")


def fetch_data(
    name_pattern=None,
    file_type=None,
    start_date=None,
    end_date=None,
    min_size=None,
    max_size=None,
    allthisword=None,
    match_case=False,
    match_whole_word=False,
    match_diacritics=False,
    exclude_words=None,
    match_case_exclude=False,
    match_whole_word_exclude=False,
    match_diacritics_exclude=False,
    folder_path=None,
):
    """Fetch file metadata records matching the advanced search criteria."""
    conn = get_db_connection()
    if conn is None:
        return []

    try:
        cursor = conn.cursor()
        conditions = ["1=1"]
        values = []

        if folder_path:
            normalized_path = os.path.normpath(folder_path).lower().strip("/\\")
            if normalized_path:
                conditions.append("LOWER(path) LIKE ?")
                values.append(f"%{normalized_path}%")

        if name_pattern:
            if match_case or match_diacritics:
                if match_whole_word:
                    conditions.append("name = ?")
                    values.append(name_pattern)
                else:
                    conditions.append("name GLOB ?")
                    values.append(f"*{_glob_escape(name_pattern)}*")
            else:
                if match_whole_word:
                    conditions.append("LOWER(name) = LOWER(?)")
                    values.append(name_pattern)
                else:
                    conditions.append("LOWER(name) LIKE LOWER(?)")
                    values.append(f"%{name_pattern}%")

        if allthisword:
            words = allthisword.split() if isinstance(allthisword, str) else [allthisword]
            for word in words:
                if match_case or match_diacritics:
                    if match_whole_word:
                        conditions.append("name = ?")
                        values.append(word)
                    else:
                        conditions.append("name GLOB ?")
                        values.append(f"*{_glob_escape(word)}*")
                else:
                    if match_whole_word:
                        conditions.append("LOWER(name) = LOWER(?)")
                        values.append(word)
                    else:
                        conditions.append("LOWER(name) LIKE LOWER(?)")
                        values.append(f"%{word}%")

        if file_type:
            conditions.append("type = ?")
            values.append(file_type.lower())

        if start_date and end_date:
            conditions.append("modification_time BETWEEN ? AND ?")
            values.extend([f"{start_date} 00:00:00", f"{end_date} 23:59:59"])
        elif start_date:
            conditions.append("modification_time >= ?")
            values.append(f"{start_date} 00:00:00")
        elif end_date:
            conditions.append("modification_time <= ?")
            values.append(f"{end_date} 23:59:59")

        min_val = int(min_size) if str(min_size).isdigit() else None
        max_val = int(max_size) if str(max_size).isdigit() else None
        if min_val is not None and max_val is not None:
            conditions.append("size BETWEEN ? AND ?")
            values.extend([min_val, max_val])
        elif min_val is not None:
            conditions.append("size >= ?")
            values.append(min_val)
        elif max_val is not None:
            conditions.append("size <= ?")
            values.append(max_val)

        if exclude_words:
            words = exclude_words.split() if isinstance(exclude_words, str) else list(exclude_words)
            for word in words:
                if match_case_exclude or match_diacritics_exclude:
                    if match_whole_word_exclude:
                        conditions.append("name != ?")
                        values.append(word)
                    else:
                        conditions.append("name NOT GLOB ?")
                        values.append(f"*{_glob_escape(word)}*")
                else:
                    if match_whole_word_exclude:
                        conditions.append("LOWER(name) != LOWER(?)")
                        values.append(word)
                    else:
                        conditions.append("LOWER(name) NOT LIKE LOWER(?)")
                        values.append(f"%{word}%")

        query = "SELECT id, name, path, type, modification_time, size FROM files WHERE " + " AND ".join(conditions)
        cursor.execute(query, tuple(values))
        results = [list(row) for row in cursor.fetchall()]
        cursor.close()
        return results
    except Exception:
        logging.error("Database error occurred", exc_info=True)
        return []
    finally:
        conn.close()
