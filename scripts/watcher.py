"""Watch RECORDINGS_DIR for new files; transcribe once file size is stable."""

import time
from config import RECORDINGS_DIR, TRANSCRIPTIONS_DIR, SUPPORTED_EXTENSIONS, PROCESSED_LOG
from transcribe import transcribe
from speakers import identify_speakers, format_transcript


POLL_INTERVAL = 2
STABLE_THRESHOLD = 10


def process(recording):
    print(f"\n{'='*60}")
    print(f"New recording: {recording.name}")
    print(f"{'='*60}", flush=True)
    try:
        entries, _ = transcribe(recording)
        if not entries:
            print("  No transcript content, skipping.", flush=True)
            return

        recording_date = recording.stem.split(" ")[0] if " " in recording.stem else ""
        labeled_entries, filename = identify_speakers(entries, recording_date)
        title = filename or recording.name
        output = format_transcript(labeled_entries, title)
        output_name = f"{filename}.txt" if filename else f"{recording.stem}.txt"
        output_path = TRANSCRIPTIONS_DIR / output_name
        output_path.write_text(output, encoding="utf-8")
        with open(PROCESSED_LOG, "a", encoding="utf-8") as f:
            f.write(f"{recording.stem}\n")
        print(f"  Saved: {output_path.name}", flush=True)
    except Exception as e:
        print(f"  Error: {e}", flush=True)


def watch():
    existing = {
        f for f in RECORDINGS_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    }
    print(f"Watching {RECORDINGS_DIR} ({len(existing)} existing files ignored)", flush=True)

    tracked = {}

    while True:
        try:
            current = {
                f for f in RECORDINGS_DIR.iterdir()
                if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
            }
            now = time.time()

            for f in current:
                if f in existing:
                    continue
                try:
                    size = f.stat().st_size
                except OSError:
                    continue

                if f in tracked:
                    entry = tracked[f]
                    if entry.get("done"):
                        continue
                    if size != entry["size"]:
                        entry["size"] = size
                        entry["stable_since"] = now
                    elif now - entry["stable_since"] >= STABLE_THRESHOLD:
                        process(f)
                        entry["done"] = True
                else:
                    tracked[f] = {"size": size, "stable_since": now}
                    print(f"New file: {f.name} (waiting for stability...)", flush=True)

            tracked = {f: v for f, v in tracked.items() if f in current}

        except Exception as e:
            print(f"Watch error: {e}", flush=True)

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    watch()
