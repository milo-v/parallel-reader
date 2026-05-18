#!/usr/bin/env python3
"""Align French and English paragraphs by (part, chapter) then sequentially.

Where paragraph counts differ within a chapter, shorter paragraphs on one
side are merged until counts balance. The result is aligned.json with one
entry per displayable unit: {part, chapter, para_index, fr, en}.
"""

import json
from collections import defaultdict

def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def group_by_chapter(paragraphs):
    chapters = defaultdict(list)
    for p in paragraphs:
        chapters[(p["part"], p["chapter"])].append(p)
    return chapters

def merge_shorter(fr_list, en_list):
    """Return (fr_merged, en_merged) with equal length by merging adjacent
    paragraphs on whichever side is longer until counts match."""
    fr = [p["fr"] for p in fr_list]
    en = [p["en"] for p in en_list]

    # Iteratively merge the last two items of the longer list
    # until lengths are equal or within 1 of each other
    max_iter = abs(len(fr) - len(en)) * 2 + 10
    iteration = 0
    while len(fr) != len(en) and iteration < max_iter:
        iteration += 1
        if len(fr) > len(en):
            # Find shortest adjacent pair in fr and merge them
            idx = min(range(len(fr) - 1), key=lambda i: len(fr[i]) + len(fr[i+1]))
            fr[idx] = fr[idx] + " " + fr[idx + 1]
            fr.pop(idx + 1)
        else:
            idx = min(range(len(en) - 1), key=lambda i: len(en[i]) + len(en[i+1]))
            en[idx] = en[idx] + " " + en[idx + 1]
            en.pop(idx + 1)

    # If still unequal, pad the shorter side with empty strings
    while len(fr) < len(en):
        fr.append("")
    while len(en) < len(fr):
        en.append("")

    return fr, en

def flatten_part(chapters_dict, part_num):
    keys = sorted(k for k in chapters_dict if k[0] == part_num)
    result = []
    for k in keys:
        result.extend(chapters_dict[k])
    return result

def align(fr_chapters, en_chapters):
    all_keys = sorted(set(fr_chapters.keys()) | set(en_chapters.keys()))
    aligned = []
    report = []

    # Part 3: the English translator moved chapter breaks relative to the French 1840.
    # Aligning chapter-by-chapter produces catastrophic drift (FR Ch9=60 vs EN Ch9=9).
    # Instead, flatten Part 3 entirely and re-align sequentially using EN chapter sizes
    # to assign chapter labels so navigation still works.
    FLAT_PARTS = {3}

    for part_num in FLAT_PARTS:
        fr_flat = flatten_part(fr_chapters, part_num)
        en_flat = flatten_part(en_chapters, part_num)
        if not fr_flat or not en_flat:
            continue

        # Use EN chapter boundaries as chapter labels for both sides
        en_keys = sorted(k for k in en_chapters if k[0] == part_num)
        en_ch_sizes = [(k[1], len(en_chapters[k])) for k in en_keys]
        total_en = sum(s for _, s in en_ch_sizes)
        n_fr = len(fr_flat)

        # Assign FR paragraphs to chapters proportionally
        fr_by_chapter = []
        idx = 0
        for ch_num, en_size in en_ch_sizes:
            count = round(n_fr * en_size / total_en)
            count = max(1, count)
            fr_by_chapter.append((ch_num, fr_flat[idx: idx + count]))
            idx += count
        if idx < n_fr:
            fr_by_chapter[-1] = (fr_by_chapter[-1][0], fr_by_chapter[-1][1] + fr_flat[idx:])

        for ch_num, fr_chunk in fr_by_chapter:
            en_chunk = en_chapters.get((part_num, ch_num), [])
            if not en_chunk:
                for i, p in enumerate(fr_chunk, 1):
                    aligned.append({"part": part_num, "chapter": ch_num,
                                    "para_index": i, "fr": p["fr"], "en": ""})
                continue
            fr_t, en_t = merge_shorter(fr_chunk, en_chunk)
            for i, (f, e) in enumerate(zip(fr_t, en_t), 1):
                aligned.append({"part": part_num, "chapter": ch_num,
                                 "para_index": i, "fr": f, "en": e})

        diff = abs(len(fr_flat) - len(en_flat))
        pct = diff / max(len(fr_flat), len(en_flat)) * 100
        report.append(f"  NOTE  Part 3 flat-aligned: FR={len(fr_flat)} EN={len(en_flat)} ({pct:.0f}% diff, chapter breaks differ between editions)")

    for key in all_keys:
        part, chapter = key
        if part in FLAT_PARTS:
            continue
        fr_list = fr_chapters.get(key, [])
        en_list = en_chapters.get(key, [])

        if not fr_list:
            report.append(f"  WARNING Part {part} Ch {chapter}: no French paragraphs")
            continue
        if not en_list:
            report.append(f"  WARNING Part {part} Ch {chapter}: no English paragraphs")
            # Still include FR-only entries
            for i, p in enumerate(fr_list, 1):
                aligned.append({"part": part, "chapter": chapter,
                                 "para_index": i, "fr": p["fr"], "en": ""})
            continue

        fr_count, en_count = len(fr_list), len(en_list)
        diff_pct = abs(fr_count - en_count) / max(fr_count, en_count) * 100
        if diff_pct > 15:
            report.append(f"  NOTE  Part {part} Ch {chapter}: FR={fr_count} EN={en_count} ({diff_pct:.0f}% diff)")

        fr_texts, en_texts = merge_shorter(fr_list, en_list)

        for i, (fr_t, en_t) in enumerate(zip(fr_texts, en_texts), 1):
            aligned.append({
                "part": part,
                "chapter": chapter,
                "para_index": i,
                "fr": fr_t,
                "en": en_t,
            })

    return aligned, report

def main():
    print("Loading …")
    fr_all = load("french.json")
    en_all = load("english.json")

    # Drop pre-book English paragraphs (part 0)
    en_all = [p for p in en_all if p["part"] > 0]

    fr_chapters = group_by_chapter(fr_all)
    en_chapters = group_by_chapter(en_all)

    print(f"French:  {len(fr_all)} paragraphs in {len(fr_chapters)} chapters")
    print(f"English: {len(en_all)} paragraphs in {len(en_chapters)} chapters")

    aligned, report = align(fr_chapters, en_chapters)

    if report:
        print("\nAlignment notes:")
        for line in report:
            print(line)

    with open("aligned.json", "w", encoding="utf-8") as f:
        json.dump(aligned, f, ensure_ascii=False, indent=2)

    print(f"\nSaved {len(aligned)} aligned units to aligned.json")

    # Per-part summary
    from collections import Counter
    counts = Counter(p["part"] for p in aligned)
    for part, n in sorted(counts.items()):
        print(f"  Part {part}: {n} units")

if __name__ == "__main__":
    main()
