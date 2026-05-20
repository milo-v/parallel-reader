#!/usr/bin/env python3
"""Static checks for reader startup and progress persistence behavior."""

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "scripts" / "reader_template.html"
INDEX = ROOT / "index.html"


def read(path):
    return path.read_text(encoding="utf-8")


def test_chapter_order_comes_from_metadata():
    template = read(TEMPLATE)
    assert "const chapterOrder = META" in template
    assert ".map(m => `${m.part}-${m.chapter}`)" in template
    assert ".filter(key => chapters[key])" in template
    assert "chapterOrder.push(key)" not in template


def test_reader_persists_and_restores_progress():
    template = read(TEMPLATE)
    assert "const STORAGE_KEY" in template
    assert "function saveReadingPosition()" in template
    assert "function getSavedPosition()" in template
    assert "function restoreSavedPosition()" in template
    assert "restoreSavedPosition() || chapterOrder[0]" in template


def test_built_reader_starts_with_first_metadata_chapter():
    index = read(INDEX)
    data_pos = index.index("const DATA = ")
    meta_pos = index.index("const META = ")
    order_pos = index.index("const chapterOrder = META")
    assert data_pos < meta_pos < order_pos
    assert '"part":1,"chapter":1' in index


if __name__ == "__main__":
    tests = [
        test_chapter_order_comes_from_metadata,
        test_reader_persists_and_restores_progress,
        test_built_reader_starts_with_first_metadata_chapter,
    ]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")
