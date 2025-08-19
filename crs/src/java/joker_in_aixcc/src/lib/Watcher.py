import os
import time
import json
from watchdog.observers.polling import PollingObserver as Observer
from watchdog.events import FileSystemEventHandler


class FileCreatedHandler(FileSystemEventHandler):
    def __init__(self, file_check_callback=None):
        self.filename_callback = file_check_callback

    def on_created(self, event):
        if event.is_directory:
            return
        filename = event.src_path
        if not self.filename_callback:
            print("Please set a filename_callback function.")
            return

        self.filename_callback(filename)

def watch_folder(folder_path, check_func):
    event_handler = FileCreatedHandler(check_func)
    observer = Observer()
    print(f"Watching folder: {folder_path}")
    observer.schedule(event_handler, folder_path, recursive=True)
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()