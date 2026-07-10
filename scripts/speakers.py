"""Map SPEAKER_XX diarization labels to real names using Anthropic Claude.

If ANTHROPIC_API_KEY or CONTEXT_FILE is not set, falls back to passing
through the diarization labels unchanged.
"""

import json
import re
import anthropic
from config import ANTHROPIC_API_KEY, ANTHROPIC_MODEL, CONTEXT_FILE


SYSTEM_PROMPT = """You are helping label speakers in a meeting transcript.

You will be given:
1. A context document describing projects and people (cached across calls)
2. A transcript with anonymous speaker labels (SPEAKER_00, SPEAKER_01, ...)
3. Optionally the recording date

Your job: infer real names for each SPEAKER_XX label from the transcript
content and the context document, and propose a short filename for the
meeting.

Respond with ONLY a JSON object of the form:
{
  "speakers": {"SPEAKER_00": "Real Name", "SPEAKER_01": "Other Name", ...},
  "filename": "YYYY-MM-DD-short-topic-slug"
}

Rules:
- Use names from the context document when they match.
- If you cannot identify a speaker, keep the original "SPEAKER_XX" label.
- Filename: lowercase, hyphen-separated, no extension, include the date
  prefix if known. Keep it under 60 chars.
"""


def _safe_filename(name):
    """Strip characters that are illegal in filenames on Windows/macOS/Linux."""
    if not name:
        return ""
    name = re.sub(r'[<>:"/\\|?*]', "-", name).strip(". ")
    return name[:80]


def _passthrough(transcript_entries):
    return transcript_entries, ""


def identify_speakers(transcript_entries, recording_date=""):
    """Return (labeled_entries, filename_suggestion)."""
    if not ANTHROPIC_API_KEY:
        print("  No ANTHROPIC_API_KEY; skipping speaker identification.", flush=True)
        return _passthrough(transcript_entries)

    if not CONTEXT_FILE or not CONTEXT_FILE.exists():
        print("  No CONTEXT_FILE available; skipping speaker identification.", flush=True)
        return _passthrough(transcript_entries)

    context = CONTEXT_FILE.read_text(encoding="utf-8")
    transcript_text = "\n".join(f"{e['speaker']}: {e['text']}" for e in transcript_entries)

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    user_content = [
        {
            "type": "text",
            "text": f"# Context: projects and people\n\n{context}",
            "cache_control": {"type": "ephemeral"},
        },
        {
            "type": "text",
            "text": (
                f"# Recording date\n{recording_date or 'unknown'}\n\n"
                f"# Transcript\n{transcript_text}\n\n"
                "Respond with ONLY the JSON object described in the system prompt."
            ),
        },
    ]

    try:
        response = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_content}],
        )
    except anthropic.APIError as e:
        print(f"  Anthropic API error: {e}", flush=True)
        return _passthrough(transcript_entries)

    try:
        text = response.content[0].text.strip()
        if text.startswith("```"):
            text = text.split("```", 2)[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip()
        result = json.loads(text)
    except (json.JSONDecodeError, IndexError, AttributeError) as e:
        print(f"  Failed to parse LLM response: {e}", flush=True)
        return _passthrough(transcript_entries)

    speakers_map = result.get("speakers", {})
    filename = _safe_filename(result.get("filename", ""))

    labeled = [
        {"speaker": speakers_map.get(e["speaker"], e["speaker"]), "text": e["text"]}
        for e in transcript_entries
    ]
    return labeled, filename


def format_transcript(entries, title=""):
    lines = []
    if title:
        lines.append(f"# {title}\n")
    current = None
    for e in entries:
        if e["speaker"] != current:
            current = e["speaker"]
            lines.append(f"\n[{current}]")
        lines.append(e["text"])
    return "\n".join(lines).strip() + "\n"
