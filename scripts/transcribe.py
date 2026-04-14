"""Deepgram transcription with speaker diarization."""

import subprocess
from pathlib import Path
from deepgram import DeepgramClient
from config import DEEPGRAM_API_KEY, DEEPGRAM_LANGUAGE, DEEPGRAM_MODEL, TMP_DIR


def compress_audio(recording_path: Path) -> Path:
    """Convert to mono 16kHz 64kbps mp3 to minimize upload size."""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    output_path = TMP_DIR / f"{recording_path.stem}.mp3"
    print(f"  Compressing {recording_path.name} -> {output_path.name}", flush=True)

    cmd = [
        "ffmpeg", "-i", str(recording_path),
        "-vn", "-ac", "1", "-ar", "16000", "-b:a", "64k",
        str(output_path), "-y", "-loglevel", "warning",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {result.stderr}")
    if not output_path.exists():
        raise RuntimeError(f"Compressed file not created: {output_path}")

    size_mb = output_path.stat().st_size / 1024 / 1024
    print(f"  Compressed: {size_mb:.1f} MB", flush=True)
    return output_path


def transcribe_with_deepgram(audio_path: Path):
    if not DEEPGRAM_API_KEY:
        raise RuntimeError("DEEPGRAM_API_KEY not set")

    client = DeepgramClient(api_key=DEEPGRAM_API_KEY)
    with open(audio_path, "rb") as f:
        audio_data = f.read()

    size_mb = audio_path.stat().st_size / 1024 / 1024
    print(f"  Uploading {size_mb:.1f} MB to Deepgram (model={DEEPGRAM_MODEL}, lang={DEEPGRAM_LANGUAGE})...", flush=True)

    return client.listen.v1.media.transcribe_file(
        request=audio_data,
        model=DEEPGRAM_MODEL,
        language=DEEPGRAM_LANGUAGE,
        smart_format=True,
        diarize=True,
        punctuate=True,
        utterances=True,
    )


def parse_deepgram_response(response):
    """Turn Deepgram response into [{speaker, text}, ...] and raw text."""
    entries = []
    raw_lines = []
    results = response.results
    utterances = results.utterances

    if utterances:
        for utt in utterances:
            speaker = f"SPEAKER_{utt.speaker:02d}" if utt.speaker is not None else "UNKNOWN"
            text = utt.transcript.strip()
            if text:
                entries.append({"speaker": speaker, "text": text})
                raw_lines.append(f"{speaker}: {text}")
    else:
        words = results.channels[0].alternatives[0].words
        if not words:
            return entries, ""

        current_speaker = None
        current_text = []
        for word in words:
            speaker = f"SPEAKER_{word.speaker:02d}" if word.speaker is not None else "UNKNOWN"
            if speaker != current_speaker:
                if current_text:
                    text = " ".join(current_text)
                    entries.append({"speaker": current_speaker, "text": text})
                    raw_lines.append(f"{current_speaker}: {text}")
                    current_text = []
                current_speaker = speaker
            current_text.append(word.punctuated_word or word.word)

        if current_text:
            text = " ".join(current_text)
            entries.append({"speaker": current_speaker, "text": text})
            raw_lines.append(f"{current_speaker}: {text}")

    return entries, "\n".join(raw_lines)


def transcribe(recording_path):
    recording = Path(recording_path)
    compressed = compress_audio(recording)
    try:
        response = transcribe_with_deepgram(compressed)
        entries, raw_text = parse_deepgram_response(response)
        print(f"  Deepgram returned {len(entries)} segments", flush=True)
        return entries, raw_text
    finally:
        if compressed.exists():
            compressed.unlink()


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python3 transcribe.py <recording_path>")
        sys.exit(1)
    entries, raw = transcribe(Path(sys.argv[1]).resolve())
    print(raw)
