import logging
import os
import sys
from datetime import datetime
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)
from dbconnection.db_utils import create_database_if_not_exists, ALLOWED_EXTENSIONS, get_db_connection, create_table, formatdate

logger = logging.getLogger(__name__)

def scan_directory(directory):
    """Scans the directory and updates the SQLite database with allowed files."""
    conn = get_db_connection()
    if conn is None:
        return
    cursor = conn.cursor()

    for root, _, files in os.walk(directory):
        for file in files:
            file_extension = os.path.splitext(file)[1].lower()
            if file_extension in ALLOWED_EXTENSIONS:
                filepath = os.path.join(root, file)
                modification_time = formatdate(os.path.getmtime(filepath))
                size = os.path.getsize(filepath)
                cursor.execute("""
                    INSERT INTO files (name, path, type, modification_time, size)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(path) DO UPDATE SET
                        name=excluded.name,
                        type=excluded.type,
                        modification_time=excluded.modification_time,
                        size=excluded.size,
                        updated_at=CURRENT_TIMESTAMP
                """, (file, filepath, file_extension, modification_time, size))

    conn.commit()
    conn.close()

def check_existing_records():
    """Checks if existing database records match files on disk."""
    conn = get_db_connection()
    if conn is None:
        return
    cursor = conn.cursor()
    cursor.execute("SELECT path FROM files")
    records = cursor.fetchall()
    for record in records:
        filepath = record[0]
        if not os.path.exists(filepath):
            cursor.execute("DELETE FROM files WHERE path = ?", (filepath,))
        else:
            modification_time = formatdate(os.path.getmtime(filepath))
            size = os.path.getsize(filepath)
            cursor.execute("UPDATE files SET modification_time=?, size=?, updated_at=CURRENT_TIMESTAMP WHERE path=?",
                           (modification_time, size, filepath))
    conn.commit()
    conn.close()

def main():
    raw_dirs = os.getenv("WATCH_DIRS", "C:/" if os.name == "nt" else "/data")
    directories = [d.strip() for d in raw_dirs.split(os.pathsep) if d.strip() and os.path.isdir(d.strip())]
    if not directories:
        logger.warning("Invalid directory path: %s", raw_dirs)
        return
    create_database_if_not_exists()
    create_table()
    for directory in directories:
        scan_directory(directory)
    check_existing_records()
    logger.info("Indexing complete.")

if __name__ == "__main__":
    main()
