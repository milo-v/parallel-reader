#!/usr/bin/env python3
"""Build index.html from an aligned.json file.

Run from the project root:
    python scripts/build_reader.py
    python scripts/build_reader.py --data data/mybook/aligned.json --out index.html
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent

def build(data_path: Path, template_path: Path, out_path: Path):
    data = json.loads(data_path.read_text(encoding="utf-8"))

    chapters = defaultdict(list)
    for item in data:
        key = (item["part"], item["chapter"])
        chapters[key].append(item)

    # Adjust part names here if building a different book
    part_names = {
        1: "Première partie",
        2: "Deuxième partie",
        3: "Troisième partie",
        4: "Quatrième partie",
        5: "Cinquième partie",
    }

    chapter_meta = [
        {
            "part": part,
            "chapter": ch,
            "part_name": part_names.get(part, f"Partie {part}"),
            "label": f"Ch. {ch}",
            "count": len(chapters[(part, ch)]),
        }
        for (part, ch) in sorted(chapters.keys())
    ]

    json_data = json.dumps(data,         ensure_ascii=False, separators=(",", ":"))
    json_meta = json.dumps(chapter_meta, ensure_ascii=False, separators=(",", ":"))

    template = template_path.read_text(encoding="utf-8")
    output   = template.replace("__DATA__", json_data).replace("__META__", json_meta)

    out_path.write_text(output, encoding="utf-8")
    print(f"Written: {out_path}  ({len(output)//1024} KB, {len(data)} paragraphs, {len(chapter_meta)} chapters)")


def main():
    root = HERE.parent
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",     default=str(root / "data/confession/aligned.json"))
    p.add_argument("--template", default=str(HERE / "reader_template.html"))
    p.add_argument("--out",      default=str(root / "index.html"))
    args = p.parse_args()
    build(Path(args.data), Path(args.template), Path(args.out))

if __name__ == "__main__":
    main()
