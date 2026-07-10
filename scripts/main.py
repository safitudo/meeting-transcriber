"""One-shot batch transcription of any untranscribed recordings."""

from config import RECORDINGS_DIR, TRANSCRIPTIONS_DIR, TMP_DIR, SUPPORTED_EXTENSIONS, PROCESSED_LOG
from transcribe import transcribe
from speakers import identify_speakers, format_transcript


def get_processed_stems():
    if not PROCESSED_LOG.exists():
        return set()
    return {line.strip() for line in PROCESSED_LOG.read_text(encoding="utf-8").splitlines() if line.strip()}


def mark_processed(stem):
    with open(PROCESSED_LOG, "a", encoding="utf-8") as f:
        f.write(f"{stem}\n")


def get_untranscribed():
    processed = get_processed_stems()
    return sorted(
        f for f in RECORDINGS_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS and f.stem not in processed
    )


def process_recording(recording):
    print(f"\nProcessing: {recording.name}")
    entries, _ = transcribe(recording)
    if not entries:
        print("  No transcript content, skipping.")
        return

    recording_date = recording.stem.split(" ")[0] if " " in recording.stem else ""
    labeled_entries, filename = identify_speakers(entries, recording_date)
    title = filename or recording.name
    output = format_transcript(labeled_entries, title)
    output_name = f"{filename}.txt" if filename else f"{recording.stem}.txt"
    output_path = TRANSCRIPTIONS_DIR / output_name
    output_path.write_text(output, encoding="utf-8")
    mark_processed(recording.stem)
    print(f"  Saved: {output_path.name}")


def cleanup_tmp():
    if TMP_DIR.exists():
        for f in TMP_DIR.iterdir():
            if f.is_file():
                f.unlink()


def main():
    recordings = get_untranscribed()
    if not recordings:
        print("No untranscribed recordings found.")
        return

    print(f"Found {len(recordings)} untranscribed recording(s):")
    for r in recordings:
        print(f"  - {r.name}")

    for recording in recordings:
        try:
            process_recording(recording)
        except Exception as e:
            print(f"  Error processing {recording.name}: {e}")

    cleanup_tmp()
    print("\nDone.")


if __name__ == "__main__":
    main()
