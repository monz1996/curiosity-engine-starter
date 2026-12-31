# Curiosity Engine — Milestone 1 starter

A local-first inventory tool for your personal media collection. It does **not**
upload, transcribe, summarize, or modify your files. It records file metadata in
a local SQLite database.

## Requirements

- Python 3.11+
- Your media folder

## Setup

```bash
python -m venv .venv
```

Activate the environment:

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

macOS / Linux:
```bash
source .venv/bin/activate
```

Install:
```bash
python -m pip install -e ".[dev]"
```

## Scan your folder

```bash
curiosity-scan "D:\path\to\your\media"
```

Or:
```bash
python -m curiosity_engine.catalog "/path/to/your/media"
```

The default database is `data/catalog.sqlite3`. To choose another location:

```bash
curiosity-scan "D:\path\to\your\media" --db "data/my-catalog.sqlite3"
```

## Run tests

```bash
pytest
```

## What this first milestone does

- Recursively inventories files.
- Classifies common image, video, audio, and document formats.
- Stores relative paths, file sizes, modification times, and MIME types.
- Skips symlinks to reduce accidental traversal outside the collection.
- Supports incremental rescans.
- Keeps the original media files untouched and local.

## What it intentionally does not do yet

- Read file contents.
- Generate AI descriptions or embeddings.
- Calculate content hashes.
- Upload files to an external service.
- Delete catalog records when source files disappear.

These are deliberate boundaries. We first establish a reliable, inspectable inventory.
The next step is adding safe metadata extraction and a processing queue.
