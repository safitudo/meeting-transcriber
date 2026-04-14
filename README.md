# meeting-transcriber

Dockerized meeting transcription pipeline. Drops audio/video recordings into a
watched folder; Deepgram produces a diarized transcript, Claude optionally
maps `SPEAKER_00 / SPEAKER_01 / ...` labels to real names using a context
document you provide.

## Features

- **Deepgram Nova-3** transcription with speaker diarization
- **Docker watcher** picks up new recordings automatically (polls for size
  stability before processing)
- **Optional speaker identification** via Anthropic Claude — provide a
  context document describing your people/projects and Claude will rewrite
  the anonymous speaker labels into real names and suggest a filename
- **Prompt caching** on the context document so repeated speaker-ID calls
  are cheap
- Configurable recordings folder, transcript output folder, and context file
  via environment variables

## Requirements

- Docker + Docker Compose
- [Deepgram API key](https://deepgram.com) (required)
- [Anthropic API key](https://console.anthropic.com) (optional — only for
  speaker identification)

## Quick start

```bash
git clone https://github.com/safitudo/meeting-transcriber.git
cd meeting-transcriber
cp .env.example .env
# edit .env with your DEEPGRAM_API_KEY (and optionally ANTHROPIC_API_KEY)
docker compose up --build
```

Drop a `.mov`, `.mp4`, `.m4a`, `.mp3`, `.wav`, `.flac`, `.ogg`, or `.webm`
file into `./recordings/`. When the file size stays stable for 10 seconds the
watcher transcribes it and writes the result to `./transcriptions/`.

## Configuration

All settings come from environment variables (see `.env.example`).

| Variable | Default | Description |
|---|---|---|
| `DEEPGRAM_API_KEY` | — | **Required.** Your Deepgram key |
| `DEEPGRAM_LANGUAGE` | `en` | Deepgram language code |
| `DEEPGRAM_MODEL` | `nova-3` | Deepgram model |
| `ANTHROPIC_API_KEY` | — | Optional. Enables speaker identification |
| `ANTHROPIC_MODEL` | `claude-opus-4-6` | Claude model for speaker ID |
| `RECORDINGS_DIR` | `./recordings` | Host folder to watch |
| `TRANSCRIPTIONS_DIR` | `./transcriptions` | Host folder for output `.txt` files |
| `CONTEXT_FILE` | `./context.md` | Markdown file describing people + projects |

## Context file format

`CONTEXT_FILE` is any markdown file that describes the people and projects
likely to appear in your meetings. The more specific you are (names, roles,
project vocabulary), the better Claude can map `SPEAKER_XX` to real people.
Example:

```markdown
# People

- **Alex Johnson** — CEO, usually runs sales calls
- **Priya Nair** — Head of Engineering, technical deep-dives
- **Jordan Lee** — Account manager for Acme Corp

# Projects

- **Project Falcon** — new customer portal, launch Q3
- **Acme migration** — moving Acme from legacy stack to the new platform
```

If `ANTHROPIC_API_KEY` or `CONTEXT_FILE` is missing, transcripts are written
with the raw `SPEAKER_XX` labels — the pipeline still works.

## Running without Docker

```bash
pip install anthropic deepgram-sdk python-dotenv
export DEEPGRAM_API_KEY=...
export RECORDINGS_DIR=/path/to/recordings
export TRANSCRIPTIONS_DIR=/path/to/transcriptions
export CONTEXT_FILE=/path/to/context.md

# one-shot batch
python scripts/main.py

# or run the watcher
python scripts/watcher.py
```

`ffmpeg` must be on PATH for audio compression.

## How it works

1. Watcher polls `RECORDINGS_DIR` every 2s for new files.
2. When a file's size is stable for 10s, it's treated as complete.
3. `ffmpeg` compresses the file to mono 16kHz 64kbps mp3.
4. Compressed audio is uploaded to Deepgram with diarization enabled.
5. Deepgram returns utterances tagged with `SPEAKER_00`, `SPEAKER_01`, ...
6. If `ANTHROPIC_API_KEY` and `CONTEXT_FILE` are set, Claude is asked to map
   each speaker label to a real name and suggest a filename. The context
   document is sent with `cache_control: ephemeral` so repeat runs cost less.
7. The labeled transcript is written to `TRANSCRIPTIONS_DIR/<filename>.txt`.
8. The recording stem is appended to `.processed` so it won't be re-run.

## License

MIT
