FROM python:3.10-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    anthropic \
    deepgram-sdk \
    python-dotenv

WORKDIR /app/scripts

CMD ["python3", "-u", "watcher.py"]
