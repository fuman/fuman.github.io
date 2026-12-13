#!/usr/bin/env python3
"""Build the static search index from study HTML files."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
SECURITY = ROOT / "security"
META_FILE = ROOT / "data" / "search-metadata.json"
OUTPUT = ROOT / "data" / "search-index.json"

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.title = []
        self.h1 = []
        self.description = ""
        self.capture = None
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style", "noscript"):
            self.skip += 1
        if tag == "title":
            self.capture = "title"
        elif tag == "h1":
            self.capture = "h1"
        elif tag == "meta" and attrs.get("name", "").lower() == "description":
            self.description = attrs.get("content", "")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.skip:
            self.skip -= 1
        if tag == self.capture:
            self.capture = None

    def handle_data(self, data):
        if self.skip:
            return
        text = re.sub(r"\\s+", " ", data).strip()
        if not text:
            return
        self.parts.append(text)
        if self.capture == "title":
            self.title.append(text)
        elif self.capture == "h1":
            self.h1.append(text)

def main():
    metadata = json.loads(META_FILE.read_text(encoding="utf-8")) if META_FILE.exists() else {}
    documents = []
    for path in sorted(SECURITY.rglob("*.html")):
        relative = path.relative_to(ROOT).as_posix()
        parser = TextExtractor()
        parser.feed(path.read_text(encoding="utf-8"))
        meta = metadata.get(relative, {})
        title = " ".join(parser.title).strip() or " ".join(parser.h1).strip() or path.stem
        heading = " ".join(parser.h1).strip()
        content = re.sub(r"\\s+", " ", " ".join(parser.parts)).strip()
        documents.append({
            "url": relative,
            "category": meta.get("category", "미분류"),
            "title": title,
            "heading": heading,
            "description": parser.description,
            "keywords": meta.get("keywords", []),
            "content": content[:50000]
        })
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({
        "version": 1,
        "generated": __import__("datetime").date.today().isoformat(),
        "documents": documents
    }, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
    print(f"Indexed {len(documents)} HTML files into {OUTPUT.relative_to(ROOT)}")

if __name__ == "__main__":
    main()
