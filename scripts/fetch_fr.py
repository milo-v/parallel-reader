#!/usr/bin/env python3
"""Fetch French text from Wikisource via MediaWiki API.

Uses 1840 edition (as requested) with automatic fallback to 1836 edition
for any part that is incomplete (Part 3 of the 1840 edition is unfinished).
"""

import json
import re
import time
import requests
from bs4 import BeautifulSoup

API = "https://fr.wikisource.org/w/api.php"

EDITIONS = {
    1840: [
        (1, "La_Confession_d’un_enfant_du_siècle_(1840)/Première_partie"),
        (2, "La_Confession_d’un_enfant_du_siècle_(1840)/Deuxième_partie"),
        (3, "La_Confession_d’un_enfant_du_siècle_(1840)/Troisième_partie"),
        (4, "La_Confession_d’un_enfant_du_siècle_(1840)/Quatrième_partie"),
        (5, "La_Confession_d’un_enfant_du_siècle_(1840)/Cinquième_partie"),
    ],
    1836: [
        (1, "La_Confession_d’un_enfant_du_siècle_(1836)/Première_partie"),
        (2, "La_Confession_d’un_enfant_du_siècle_(1836)/Deuxième_partie"),
        (3, "La_Confession_d’un_enfant_du_siècle_(1836)/Troisième_partie"),
        (4, "La_Confession_d’un_enfant_du_siècle_(1836)/Quatrième_partie"),
        (5, "La_Confession_d’un_enfant_du_siècle_(1836)/Cinquième_partie"),
    ],
}

CHAPITRE_RE = re.compile(r"^(CHAPITRE\s+\S+)", re.IGNORECASE)
SKIP_CLASSES = {
    "ws-noexport", "headertemplate", "footertemplate",
    "headertemplate-author", "headertemplate-title", "headertemplate-reference",
}


def fetch_html(title):
    params = {
        "action": "parse",
        "page": title,
        "prop": "text",
        "format": "json",
        "disablelimitreport": 1,
    }
    r = requests.get(API, params=params,
                     headers={"User-Agent": "parallel-reader-bot/1.0"}, timeout=30)
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError(f"API error for {title!r}: {data['error']}")
    return data["parse"]["text"]["*"]


def parse_part(html, part_num):
    soup = BeautifulSoup(html, "html.parser")
    container = soup.find("div", {"class": "prp-pages-output"})
    if not container:
        container = soup.find("div", {"class": "mw-content-text"})
    if not container:
        raise RuntimeError("Cannot find content container")

    paragraphs = []
    chapter_num = 0
    seen = set()

    for tag in container.descendants:
        if not hasattr(tag, "name") or tag.name is None:
            continue

        classes = set(tag.get("class", []))

        # Skip navigation/metadata blocks
        if tag.name == "div" and classes & SKIP_CLASSES:
            continue

        # Chapter heading tags (h2, h3, h4)
        if tag.name in ("h2", "h3", "h4") and CHAPITRE_RE.search(tag.get_text(strip=True)):
            chapter_num += 1
            continue

        if tag.name == "p":
            # Skip if inside a skippable div
            parent = tag.parent
            if parent and parent.name == "div" and set(parent.get("class", [])) & SKIP_CLASSES:
                continue

            # Remove page-number spans before extracting text
            for span in tag.find_all("span", {"class": "ws-pagenum"}):
                span.decompose()

            # Use \n separator to preserve line breaks inside the <p>
            raw_block = tag.get_text(separator="\n")
            raw_block = raw_block.replace("\xa0", " ")

            # Split into lines — each non-empty line is a potential paragraph
            lines = [re.sub(r"\s+", " ", ln).strip() for ln in raw_block.splitlines()]

            for raw in lines:
                if not raw:
                    continue

                # Chapter header embedded in text
                m = CHAPITRE_RE.match(raw)
                if m:
                    chapter_num += 1
                    raw = raw[len(m.group(1)):].strip()

                if len(raw) < 15:
                    continue

                # Deduplicate
                key = raw[:60]
                if key in seen:
                    continue
                seen.add(key)

                paragraphs.append({
                    "part": part_num,
                    "chapter": max(chapter_num, 1),
                    "para_index": None,
                    "fr": raw,
                })

    # Number paragraphs within each chapter
    ch_counter = {}
    for p in paragraphs:
        k = (p["part"], p["chapter"])
        ch_counter[k] = ch_counter.get(k, 0) + 1
        p["para_index"] = ch_counter[k]

    return paragraphs, chapter_num


def main():
    all_paragraphs = []

    for part_num in range(1, 6):
        # Try 1840 first
        title_1840 = dict(EDITIONS[1840])[part_num]
        title_1836 = dict(EDITIONS[1836])[part_num]

        print(f"\nPart {part_num} — trying 1840 edition …")
        try:
            html = fetch_html(title_1840)
            paras, chapters = parse_part(html, part_num)
            edition_used = 1840
        except Exception as e:
            print(f"  1840 failed ({e}), trying 1836 …")
            paras, chapters = [], 0

        # Fall back to 1836 if the 1840 part has too little content
        if len(paras) < 20:
            print(f"  1840 edition only gave {len(paras)} paragraphs — using 1836 fallback")
            time.sleep(2)
            html = fetch_html(title_1836)
            paras, chapters = parse_part(html, part_num)
            edition_used = 1836

        print(f"  → Part {part_num} ({edition_used}): {len(paras)} paragraphs, {chapters} chapters")
        all_paragraphs.extend(paras)
        time.sleep(1.5)

    with open("french.json", "w", encoding="utf-8") as f:
        json.dump(all_paragraphs, f, ensure_ascii=False, indent=2)

    print(f"\nTotal: {len(all_paragraphs)} paragraphs saved to french.json")

    # Summary by part/chapter
    from collections import Counter
    counts = Counter((p["part"], p["chapter"]) for p in all_paragraphs)
    for (part, ch), n in sorted(counts.items()):
        print(f"  Part {part} Ch {ch:2d}: {n:3d} paras")


if __name__ == "__main__":
    main()
