# Parallel Reading

A self-contained bilingual reader. Click any French paragraph to reveal its English translation inline.

**Live:** hosted on GitHub Pages → `index.html`

---

## Current book

**La Confession d'un enfant du siècle** — Alfred de Musset (1840)
- French: Wikisource (1840 Charpentier edition; Part 3 from the same page)
- English: Project Gutenberg #9869, tr. Kendall Warren

---

## Reading

Open `index.html` in any browser — no server required.

- Click a paragraph → shows translation below it
- **Tout afficher** → reveals all translations at once
- **Tout fermer** / `Esc` → collapses everything
- `Alt + →/←` → next/previous chapter
- Mobile: chapter selector dropdown in the toolbar

---

## Adding a new book

### 1. Fetch the texts

Copy and adapt `scripts/fetch_fr.py` (or `fetch_en.py`) for your sources.

Both scripts produce a JSON array of paragraph objects:

```json
[
  { "part": 1, "chapter": 1, "para_index": 1, "fr": "..." },
  ...
]
```

Key decisions:
- **Part / chapter numbering**: use the book's own structure. Single-part books can use `"part": 1` throughout.
- **Paragraph granularity**: one natural prose paragraph per entry. Avoid splitting dialogue lines into individual entries — they align poorly.
- **Wikisource**: content lives in `div.prp-pages-output`. Chapters may be `<h3>` headings or embedded inline as `CHAPITRE X\n…` inside a single `<p>` block — the script handles both. Use the MediaWiki API (`/w/api.php?action=parse`) to avoid rate limits.
- **Gutenberg**: strip the header/footer between the `*** START/END ***` markers. Part/chapter markers are centered all-caps lines.

### 2. Align

```bash
python scripts/align.py  # reads french.json + english.json → aligned.json
```

The aligner groups by `(part, chapter)` and merges the shorter side's adjacent paragraphs until counts match. Check the alignment notes it prints:

- **< 20% diff**: fine, merging is minimal.
- **20–40% diff**: acceptable; some paragraphs will be paired with merged neighbors.
- **> 40% diff**: the chapter boundaries likely differ between editions. Set `FLAT_PARTS` in `align.py` to flatten those parts and re-align sequentially across the whole part.

### 3. Build the reader

```bash
python scripts/build_reader.py \
  --data  data/mybook/aligned.json \
  --out   index.html
```

For a different book, also update `part_names` in `build_reader.py` and the sidebar title in `scripts/reader_template.html`.

---

## Project layout

```
index.html                  ← built reader (GitHub Pages root)
scripts/
  fetch_fr.py               ← Wikisource scraper
  fetch_en.py               ← Gutenberg parser
  align.py                  ← paragraph aligner
  build_reader.py           ← injects data into template
  reader_template.html      ← reader UI
data/
  confession/
    french.json             ← raw paragraphs (FR)
    english.json            ← raw paragraphs (EN)
    aligned.json            ← merged output used to build index.html
```
