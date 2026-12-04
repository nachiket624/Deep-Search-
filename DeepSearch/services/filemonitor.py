import os
import sys
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)
import time
import logging
from datetime import datetime
from watchdog.observers import Observer
from watchdog.observers.polling import PollingObserver
from watchdog.events import FileSystemEventHandler
import psutil  # <-- NEW IMPORT

from dbconnection.db_utils import (
    create_database_if_not_exists,
    create_table,
    ALLOWED_EXTENSIONS,
    get_db_connection,
    formatdate
)
from core.index_manager import (
    add_document_to_index,
    remove_document_from_index,
    update_document_in_index,
)

# --- Log file maintenance ---
LOG_FILE = os.path.join(os.getenv('LOG_DIR', '.'), 'deepsearchapp.log')
MAX_LOG_SIZE_MB = 20

if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > MAX_LOG_SIZE_MB * 1024 * 1024:
    os.remove(LOG_FILE)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# --- DB Update Function (Metadata Only) ---
def update_file_record(filepath):
    conn = None
    try:
        conn = get_db_connection()
        if conn is None:
            return
        cursor = conn.cursor()
        if os.path.exists(filepath):
            file = os.path.basename(filepath)
            file_extension = os.path.splitext(file)[1].lower()
            if file_extension in ALLOWED_EXTENSIONS:
                modification_time = formatdate(os.path.getmtime(filepath))
                size = os.path.getsize(filepath)
                cursor.execute(
                    """
                    INSERT INTO files (name, path, type, modification_time, size)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(path) DO UPDATE SET
                        name = excluded.name,
                        type = excluded.type,
                        modification_time = excluded.modification_time,
                        size = excluded.size,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (file, filepath, file_extension, modification_time, size),
                )
                logging.info(f"Indexed/Updated: {filepath}")
        else:
            cursor.execute("DELETE FROM files WHERE path = ?", (filepath,))
            logging.info(f"Deleted from DB: {filepath}")
        conn.commit()
    except Exception:
        logging.exception(f"Error updating record for file: {filepath}")
    finally:
        if conn:
            conn.close()


def handle_indexing(file_path, action):
    """Metadata-only mode: file content indexing is disabled."""
    return


def initial_metadata_scan(directories):
    """Ensure existing files in watched directories are present in SQLite."""
    for directory in directories:
        for root, _, files in os.walk(directory):
            for fname in files:
                update_file_record(os.path.join(root, fname))

# --- Watchdog Event Handler ---
class FileEventHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if not event.is_directory:
            logging.info(f"File modified: {event.src_path}")
            update_file_record(event.src_path)
            handle_indexing(event.src_path, "update")

    def on_created(self, event):
        if not event.is_directory:
            logging.info(f"File created: {event.src_path}")
            update_file_record(event.src_path)
            handle_indexing(event.src_path, "add")

    def on_deleted(self, event):
        if not event.is_directory:
            logging.info(f"File deleted: {event.src_path}")
            update_file_record(event.src_path)
            handle_indexing(event.src_path, "remove")

    def on_moved(self, event):
        if not event.is_directory:
            logging.info(f"File moved from {event.src_path} to {event.dest_path}")
            update_file_record(event.src_path)
            update_file_record(event.dest_path)

# --- Get Internal Drives ---
def get_internal_drives():
    watch_dirs = os.getenv("WATCH_DIRS")
    if watch_dirs:
        return [d.strip() for d in watch_dirs.split(os.pathsep) if d.strip() and os.path.isdir(d.strip())]
    drives = []
    partitions = psutil.disk_partitions(all=False)
    for p in partitions:
        if ('fixed' in p.opts.lower() or p.fstype) and os.path.isdir(p.mountpoint):
            drives.append(p.mountpoint)
    return drives

# --- Main Function ---
def main():
    drives = get_internal_drives()
    if not drives:
        logging.error("No valid internal drives found to monitor.")
        return

    create_database_if_not_exists()
    create_table()
    initial_metadata_scan(drives)

    use_polling = os.getenv("WATCH_POLLING", "").lower() in ("1", "true", "yes")
    observer_cls = PollingObserver if use_polling else Observer
    observers = []
    for drive in drives:
        logging.info(f"Monitoring started on: {drive} (polling={use_polling})")
        event_handler = FileEventHandler()
        observer = observer_cls()
        observer.schedule(event_handler, drive, recursive=True)
        observer.start()
        observers.append(observer)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        for observer in observers:
            observer.stop()
        logging.info("Monitoring stopped by user.")
    except Exception as e:
        logging.exception("Unexpected error occurred in observer loop.")
    finally:
        for observer in observers:
            observer.join()

if __name__ == "__main__":
    main()
