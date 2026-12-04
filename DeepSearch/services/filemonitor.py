import json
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
            name = os.path.basename(filepath)
            is_dir = os.path.isdir(filepath)
            if is_dir:
                if name.lower() in SKIP_DIR_NAMES:
                    return
                file_extension = "folder"
                size = 0
            else:
                file_extension = os.path.splitext(name)[1].lower()
                if file_extension not in ALLOWED_EXTENSIONS:
                    return
                size = os.path.getsize(filepath)
            modification_time = formatdate(os.path.getmtime(filepath))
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
                (name, filepath, file_extension, modification_time, size),
            )
            logging.info(f"Indexed/Updated: {filepath}")
        else:
            cursor.execute("DELETE FROM files WHERE path = ? OR path LIKE ?", (filepath, filepath + os.sep + "%"))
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


SKIP_DIR_NAMES = {"$recycle.bin", "system volume information", "windows", "programdata", ".git", "__pycache__", "node_modules", ".venv"}


def initial_metadata_scan(directories):
    """Ensure existing folders and files in watched directories are present in SQLite."""
    for directory in directories:
        for root, dirs, files in os.walk(directory):
            dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIR_NAMES]
            for dname in dirs:
                update_file_record(os.path.join(root, dname))
            for fname in files:
                update_file_record(os.path.join(root, fname))

# --- Watchdog Event Handler ---
class FileEventHandler(FileSystemEventHandler):
    def on_modified(self, event):
        logging.info(f"Modified: {event.src_path}")
        update_file_record(event.src_path)

    def on_created(self, event):
        logging.info(f"Created: {event.src_path}")
        update_file_record(event.src_path)
        if event.is_directory:
            initial_metadata_scan([event.src_path])

    def on_deleted(self, event):
        logging.info(f"Deleted: {event.src_path}")
        update_file_record(event.src_path)

    def on_moved(self, event):
        logging.info(f"Moved from {event.src_path} to {event.dest_path}")
        update_file_record(event.src_path)
        update_file_record(event.dest_path)
        if event.is_directory:
            initial_metadata_scan([event.dest_path])

WATCH_DIRS_FILE = os.path.join(os.path.expanduser("~"), ".myapp_watch_dirs.json")


def load_saved_watch_dirs():
    """Return user-configured watched folders if saved."""
    try:
        if os.path.exists(WATCH_DIRS_FILE):
            with open(WATCH_DIRS_FILE, "r", encoding="utf-8") as f:
                dirs = json.load(f)
            return [d for d in dirs if isinstance(d, str) and os.path.isdir(d)]
    except Exception:
        pass
    return []


def save_watch_dirs(dirs):
    """Persist user-configured watched folders."""
    with open(WATCH_DIRS_FILE, "w", encoding="utf-8") as f:
        json.dump(list(dict.fromkeys(dirs)), f, indent=2)


# --- Get Internal Drives ---
def get_internal_drives():
    watch_dirs = os.getenv("WATCH_DIRS")
    if watch_dirs:
        return [d.strip() for d in watch_dirs.split(os.pathsep) if d.strip() and os.path.isdir(d.strip())]
    saved = load_saved_watch_dirs()
    if saved:
        return saved
    if os.name == "nt":
        candidates = [
            os.path.join(os.path.expanduser("~"), "Documents"),
            os.path.join(os.path.expanduser("~"), "Desktop"),
            os.path.join(os.path.expanduser("~"), "Downloads"),
        ]
        onedrive = os.environ.get("OneDrive") or os.environ.get("OneDriveConsumer")
        if onedrive:
            candidates.extend([
                os.path.join(onedrive, "Documents"),
                os.path.join(onedrive, "Desktop"),
            ])
        valid = [d for d in dict.fromkeys(candidates) if os.path.isdir(d)]
        if valid:
            return valid
    drives = []
    partitions = psutil.disk_partitions(all=False)
    for p in partitions:
        if ('fixed' in p.opts.lower() or p.fstype) and os.path.isdir(p.mountpoint):
            drives.append(p.mountpoint)
    return drives


def start_background_monitor():
    """Start watchdog observers + initial scan in a daemon thread and return observers."""
    import threading

    drives = get_internal_drives()
    if not drives:
        logging.error("No valid directories found to monitor.")
        return []

    create_database_if_not_exists()
    create_table()

    use_polling = os.getenv("WATCH_POLLING", "").lower() in ("1", "true", "yes")
    observers = []
    for drive in drives:
        logging.info(f"Monitoring started on: {drive} (polling={use_polling})")
        event_handler = FileEventHandler()
        observer = PollingObserver(timeout=0.5) if use_polling else Observer()
        observer.schedule(event_handler, drive, recursive=True)
        observer.start()
        observers.append(observer)

    threading.Thread(target=initial_metadata_scan, args=(drives,), daemon=True).start()
    return observers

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
    observers = []
    for drive in drives:
        logging.info(f"Monitoring started on: {drive} (polling={use_polling})")
        event_handler = FileEventHandler()
        observer = PollingObserver(timeout=0.5) if use_polling else Observer()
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
