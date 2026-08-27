import time
from pathlib import Path

from watchdog.observers.polling import PollingObserver
from watchdog.events import FileSystemEventHandler

import extract_invoices

WAIT_SECONDS = 5

class InvoiceHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        if not event.src_path.lower().endswith(".pdf"):
            return

        print(f"\nNew file detected: {Path(event.src_path).name}")
        print(f"Waiting {WAIT_SECONDS} seconds for the copy to finish...")
        time.sleep(WAIT_SECONDS)

        print("Running the extractor...")
        extract_invoices.main()

def main():
    input_folder = Path("input")
    input_folder.mkdir(exist_ok=True)

    handler = InvoiceHandler()
    observer = PollingObserver(timeout=1)
    observer.schedule(handler, str(input_folder), recursive=False)
    observer.start()

    print(f"Watching '{input_folder}' for new PDF files...")
    print("Drop invoices in there any time. Press Ctrl+C to stop.\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        print("\nStopped watching.")
    observer.join()


if __name__ == "__main__":
    main()