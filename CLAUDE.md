# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

A self-contained bilingual reader that renders a single `index.html` (no server, no build system). The pipeline is: fetch raw text → align paragraphs → build HTML.

## Commands

All scripts run from the project root with the `.venv` active:

```bash
source .venv/bin/activate

# Fetch texts (adapt scripts per book/source)
python scripts/fetch_fr.py
python scripts/fetch_en.py

# Align (reads french.json + english.json in cwd, writes aligned.json)
cd data/confession && python ../../scripts/align.py

# Build the reader
python scripts/build_reader.py                             # uses defaults
python scripts/build_reader.py --data data/mybook/aligned.json --out index.html

# Test the template rendering
python scripts/test_reader_template.py
```

Open `index.html` directly in any browser — no server needed.

## Architecture

The reader is a **single self-contained HTML file**. `build_reader.py` injects JSON data into `scripts/reader_template.html` by replacing two sentinel strings:

- `__DATA__` → the full `aligned.json` array (one object per paragraph: `{part, chapter, para_index, fr, en}`)
- `__META__` → a chapter metadata array (`{part, chapter, part_name, label, count}`)

All application logic (chapter navigation, paragraph toggling, progress tracking, conjugation popup) lives as inline `<script>` in `reader_template.html`. Styling is inline `<style>` in the same file. There are no external dependencies.

## Data pipeline details

**Paragraph schema** (all JSON files):
```json
{ "part": 1, "chapter": 1, "para_index": 1, "fr": "...", "en": "..." }
```

**Alignment** (`align.py`): groups paragraphs by `(part, chapter)` and merges adjacent short paragraphs on whichever side has more until counts match. Parts with mismatched chapter boundaries between editions should be listed in `FLAT_PARTS` — these are flattened across the whole part and re-aligned sequentially using one side's chapter sizes to assign labels.

**Book-specific config in `build_reader.py`**: `part_names` dict maps part number → display name. Update this and the sidebar title in `reader_template.html` when adding a new book.

## Key UI behaviors (in reader_template.html)

- Click a French paragraph → toggles its English translation inline
- Progress is saved to `localStorage` per chapter
- Conjugation popup: select French text → popup shows verb conjugation (calls an external conjugation lookup)
- `Alt+→/←`: next/previous chapter; `Esc`: collapse all translations
- Mobile: sidebar collapses, chapter selector appears as a `<select>` in the toolbar
