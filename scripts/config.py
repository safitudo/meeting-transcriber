"""Configuration via environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(os.getenv("BASE_DIR", "/app"))

RECORDINGS_DIR = Path(os.getenv("RECORDINGS_DIR", str(BASE_DIR / "recordings")))
TRANSCRIPTIONS_DIR = Path(os.getenv("TRANSCRIPTIONS_DIR", str(BASE_DIR / "transcriptions")))
TMP_DIR = Path(os.getenv("TMP_DIR", str(BASE_DIR / "tmp")))

CONTEXT_FILE = os.getenv("CONTEXT_FILE")
CONTEXT_FILE = Path(CONTEXT_FILE) if CONTEXT_FILE else None

PROCESSED_LOG = Path(os.getenv("PROCESSED_LOG", str(BASE_DIR / ".processed")))

SUPPORTED_EXTENSIONS = {".mov", ".mp4", ".m4a", ".mp3", ".wav", ".flac", ".ogg", ".webm"}

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")
DEEPGRAM_LANGUAGE = os.getenv("DEEPGRAM_LANGUAGE", "en")
DEEPGRAM_MODEL = os.getenv("DEEPGRAM_MODEL", "nova-3")

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-opus-4-6")

for d in (RECORDINGS_DIR, TRANSCRIPTIONS_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)
