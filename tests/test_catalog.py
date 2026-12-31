from pathlib import Path
from curiosity_engine.catalog import classify, scan

def test_classify():
    assert classify(Path("clip.MP4")) == "video"
    assert classify(Path("photo.webp")) == "image"
    assert classify(Path("voice.m4a")) == "audio"
    assert classify(Path("notes.pdf")) == "document"
    assert classify(Path("archive.zip")) == "other"

def test_scan_is_incremental(tmp_path):
    media = tmp_path / "media"
    media.mkdir()
    (media / "clip.mp4").write_bytes(b"video placeholder")
    (media / "photo.jpg").write_bytes(b"image placeholder")
    db = tmp_path / "data" / "catalog.sqlite3"

    first = scan(media, db)
    assert first["discovered"] == 2

    second = scan(media, db)
    assert second["unchanged"] == 2
    assert second["discovered"] == 0

def test_changed_file_is_updated(tmp_path):
    media = tmp_path / "media"
    media.mkdir()
    item = media / "notes.txt"
    item.write_text("first", encoding="utf-8")
    db = tmp_path / "catalog.sqlite3"

    scan(media, db)
    item.write_text("changed content with a different size", encoding="utf-8")
    result = scan(media, db)
    assert result["updated"] == 1
