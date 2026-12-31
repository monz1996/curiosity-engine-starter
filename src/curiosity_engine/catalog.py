from __future__ import annotations

import argparse
import mimetypes
import os
import sqlite3
from pathlib import Path
from typing import Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS media_files (
    id INTEGER PRIMARY KEY,
    relative_path TEXT NOT NULL UNIQUE,
    filename TEXT NOT NULL,
    extension TEXT NOT NULL,
    media_type TEXT NOT NULL,
    mime_type TEXT,
    size_bytes INTEGER NOT NULL,
    modified_ns INTEGER NOT NULL,
    content_hash TEXT,
    scan_status TEXT NOT NULL DEFAULT 'discovered',
    last_scanned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_media_type ON media_files(media_type);
CREATE INDEX IF NOT EXISTS idx_extension ON media_files(extension);
"""

MEDIA_EXTENSIONS = {
    "image": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff", ".heic"},
    "video": {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"},
    "audio": {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"},
    "document": {".pdf", ".txt", ".md", ".docx", ".pptx", ".html", ".epub"},
}

def classify(path: Path) -> str:
    suffix = path.suffix.lower()
    for media_type, extensions in MEDIA_EXTENSIONS.items():
        if suffix in extensions:
            return media_type
    return "other"

def iter_files(folder: Path) -> Iterator[Path]:
    """Walk without following directory symlinks; skip files we cannot stat."""
    for current, dirs, names in os.walk(folder, followlinks=False):
        dirs[:] = [d for d in dirs if not (Path(current) / d).is_symlink()]
        for name in names:
            path = Path(current) / name
            if path.is_symlink():
                continue
            try:
                if path.is_file():
                    yield path
            except OSError:
                continue

def initialize(db: sqlite3.Connection) -> None:
    db.executescript(SCHEMA)
    db.commit()

def scan(folder: Path, database: Path) -> dict[str, int]:
    folder = folder.expanduser().resolve()
    if not folder.is_dir():
        raise NotADirectoryError(f"Media folder does not exist: {folder}")

    database.parent.mkdir(parents=True, exist_ok=True)
    counts = {"discovered": 0, "updated": 0, "unchanged": 0, "errors": 0}

    with sqlite3.connect(database) as db:
        initialize(db)
        for path in iter_files(folder):
            try:
                stat = path.stat()
                relative = path.relative_to(folder).as_posix()
                extension = path.suffix.lower()
                media_type = classify(path)
                mime_type, _ = mimetypes.guess_type(path.name)

                existing = db.execute(
                    "SELECT size_bytes, modified_ns FROM media_files WHERE relative_path = ?",
                    (relative,),
                ).fetchone()

                if existing == (stat.st_size, stat.st_mtime_ns):
                    counts["unchanged"] += 1
                    continue

                db.execute(
                    """
                    INSERT INTO media_files
                    (relative_path, filename, extension, media_type, mime_type,
                     size_bytes, modified_ns, content_hash, scan_status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, NULL, 'discovered')
                    ON CONFLICT(relative_path) DO UPDATE SET
                      filename=excluded.filename,
                      extension=excluded.extension,
                      media_type=excluded.media_type,
                      mime_type=excluded.mime_type,
                      size_bytes=excluded.size_bytes,
                      modified_ns=excluded.modified_ns,
                      content_hash=NULL,
                      scan_status='discovered',
                      last_scanned_at=CURRENT_TIMESTAMP
                    """,
                    (relative, path.name, extension, media_type, mime_type,
                     stat.st_size, stat.st_mtime_ns),
                )
                counts["updated" if existing else "discovered"] += 1
            except OSError:
                counts["errors"] += 1
        db.commit()

    return counts

def main() -> None:
    parser = argparse.ArgumentParser(description="Inventory a local media collection.")
    parser.add_argument("folder", type=Path, help="Root folder containing your media")
    parser.add_argument("--db", type=Path, default=Path("data/catalog.sqlite3"))
    args = parser.parse_args()

    counts = scan(args.folder, args.db)
    print(f"Catalog: {args.db.resolve()}")
    for key, value in counts.items():
        print(f"{key:>10}: {value}")

    with sqlite3.connect(args.db) as db:
        rows = db.execute(
            "SELECT media_type, COUNT(*) FROM media_files GROUP BY media_type ORDER BY media_type"
        ).fetchall()
    print("\nFiles by type:")
    for media_type, count in rows:
        print(f"  {media_type:>10}: {count}")

if __name__ == "__main__":
    main()
