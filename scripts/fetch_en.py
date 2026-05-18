#!/usr/bin/env python3
"""Fetch English translation from Project Gutenberg #9869 and parse into paragraphs."""

import json
import re
import requests

URL = "http://www.gutenberg.org/cache/epub/9869/pg9869.txt"

PART_RE    = re.compile(r"^\s*PART\s+(I{1,3}|IV|V?I{0,3}|IX|X{1,3})\s*$")
CHAPTER_RE = re.compile(r"^\s*CHAPTER\s+(I{1,3}|IV|V?I{0,3}|IX|X{1,3}|L?X{0,3})\s*$")

ROMAN_TO_INT = {
    "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5,
    "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10,
    "XI": 11, "XII": 12, "XIII": 13, "XIV": 14, "XV": 15,
}

def fetch_text():
    print("Downloading Gutenberg text …")
    r = requests.get(URL, headers={"User-Agent": "parallel-reader-bot/1.0"}, timeout=60)
    r.raise_for_status()
    return r.text

def strip_gutenberg(text):
    start_marker = "*** START OF THE PROJECT GUTENBERG EBOOK"
    end_marker   = "*** END OF THE PROJECT GUTENBERG EBOOK"
    s = text.find(start_marker)
    e = text.find(end_marker)
    if s == -1 or e == -1:
        raise RuntimeError("Could not find Gutenberg start/end markers")
    # Skip to end of the start marker line
    s = text.index("\n", s) + 1
    return text[s:e]

def parse(text):
    lines = text.splitlines()
    paragraphs = []
    current_part = 0
    current_chapter = 0
    buf = []

    def flush():
        nonlocal buf
        raw = " ".join(buf).strip()
        raw = re.sub(r"\s+", " ", raw)
        if len(raw) > 20:
            paragraphs.append({
                "part": current_part,
                "chapter": current_chapter,
                "para_index": None,
                "en": raw,
            })
        buf = []

    for line in lines:
        stripped = line.strip()

        m_part = PART_RE.match(stripped)
        m_ch   = CHAPTER_RE.match(stripped)

        if m_part:
            flush()
            current_part    = ROMAN_TO_INT.get(m_part.group(1).upper(), current_part + 1)
            current_chapter = 0
            continue

        if m_ch:
            flush()
            current_chapter = ROMAN_TO_INT.get(m_ch.group(1).upper(), current_chapter + 1)
            continue

        if stripped == "":
            flush()
        else:
            buf.append(stripped)

    flush()

    # Number paragraphs within each chapter
    ch_counter = {}
    for p in paragraphs:
        key = (p["part"], p["chapter"])
        ch_counter[key] = ch_counter.get(key, 0) + 1
        p["para_index"] = ch_counter[key]

    return paragraphs

def main():
    raw = fetch_text()
    body = strip_gutenberg(raw)
    paragraphs = parse(body)

    # Report structure
    from collections import Counter
    part_counts = Counter((p["part"], p["chapter"]) for p in paragraphs)
    part_summary = {}
    for (part, ch), cnt in sorted(part_counts.items()):
        part_summary.setdefault(part, {})[ch] = cnt
    for part, chs in sorted(part_summary.items()):
        total = sum(chs.values())
        print(f"  Part {part}: {len(chs)} chapters, {total} paragraphs")

    with open("english.json", "w", encoding="utf-8") as f:
        json.dump(paragraphs, f, ensure_ascii=False, indent=2)
    print(f"\nSaved {len(paragraphs)} paragraphs to english.json")

if __name__ == "__main__":
    main()
