#!/usr/bin/env python3
"""RoundRects: Blogger Takeout vs current rendered Jekyll posts."""

from pathlib import Path
from html.parser import HTMLParser
from difflib import SequenceMatcher
from collections import Counter
import xml.etree.ElementTree as ET
import re
import sys

FEED = (
    Path.home()
    / "Downloads/Takeout/Blogger/Blogs/RoundRects()/feed.atom"
)

SITE = Path("_site")

ATOM = "{http://www.w3.org/2005/Atom}"
BLOGGER = "{http://schemas.google.com/blogger/2018}"

class ContentExtractor(HTMLParser):
    def __init__(self, article_only=False):
        super().__init__(convert_charrefs=True)
        self.article_only = article_only
        self.depth = 0
        self.found = False
        self.parts = []
        self.skip = 0

    def active(self):
        return not self.article_only or self.depth > 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if self.article_only:
            classes = attrs.get("class", "").split()
            if self.depth == 0:
                if tag == "div" and "post-content" in classes:
                    self.depth = 1
                    self.found = True
                return
            if tag not in {
                "area", "base", "br", "col", "embed", "hr",
                "img", "input", "link", "meta", "param",
                "source", "track", "wbr",
            }:
                self.depth += 1

        if tag in ("script", "style"):
            self.skip += 1

        if self.active() and not self.skip:
            if tag in ("p", "div", "br", "li", "blockquote",
                       "pre", "h1", "h2", "h3", "h4", "hr"):
                self.parts.append(" ")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
    # Explicitly self-closing non-void elements need
    # their matching depth adjustment.
        if self.article_only and self.depth > 0 and tag not in {
            "area", "base", "br", "col", "embed", "hr",
            "img", "input", "link", "meta", "param",
            "source", "track", "wbr",
        }:
            self.depth -= 1

    def handle_endtag(self, tag):
        if not self.active():
            return

        if tag in ("script", "style") and self.skip:
            self.skip -= 1

        if not self.skip and tag in (
            "p", "div", "li", "blockquote", "pre",
            "h1", "h2", "h3", "h4"
        ):
            self.parts.append(" ")

        if self.article_only:
            self.depth -= 1

    def handle_data(self, data):
        if self.active() and not self.skip:
            self.parts.append(data)

    def text(self):
        return " ".join("".join(self.parts).split())

def extract(text, article_only=False):
    parser = ContentExtractor(article_only)
    parser.feed(text)
    return parser.text(), parser.found

def rendered_path(permalink):
    relative = permalink.lstrip("/")
    path = SITE / relative

    if permalink.endswith("/"):
        return path / "index.html"
    if not Path(relative).suffix:
        return path / "index.html"
    return path

def preview_differences(a, b):
    original = a.split()
    current = b.split()

    matcher = SequenceMatcher(
        None, original, current, autojunk=False
    )

    changes = [
        op for op in matcher.get_opcodes()
        if op[0] != "equal"
    ]

    print(f"    Difference groups: {len(changes)}")

    for number, (kind, a1, a2, b1, b2) in enumerate(changes, 1):
        print(f"\n    [{number}] {kind.upper()}")

        print(
            "      ORIGINAL:",
            " ".join(original[max(0, a1-8):min(len(original), a2+8)])
        )

        print(
            "      CURRENT: ",
            " ".join(current[max(0, b1-8):min(len(current), b2+8)])
        )

def main():
    root = ET.parse(FEED).getroot()

    posts = [
        entry
        for entry in root.findall(f"{ATOM}entry")
        if entry.findtext(f"{BLOGGER}type") == "POST"
        and entry.findtext(f"{BLOGGER}status") == "LIVE"
    ]

    results = Counter()

    print("ROUNDRECTS — FINAL RENDERED CONTENT FIDELITY")
    print("=" * 65)

    for entry in sorted(
        posts,
        key=lambda e: e.findtext(f"{BLOGGER}filename") or ""
    ):
        permalink = entry.findtext(f"{BLOGGER}filename") or ""
        original_html = entry.findtext(f"{ATOM}content") or ""

        target = rendered_path(permalink)

        if not target.is_file():
            print(f"FAIL    {permalink}: generated page missing")
            results["FAIL"] += 1
            continue

        original, _ = extract(original_html)

        rendered, found = extract(
            target.read_text(encoding="utf-8"),
            article_only=True
        )

        if not found:
            print(f"FAIL    {permalink}: post-content not found")
            results["FAIL"] += 1
            continue

        if original == rendered:
            print(f"MATCH   {permalink}")
            results["MATCH"] += 1
        else:
            print(f"REVIEW  {permalink}")
            results["REVIEW"] += 1

            similarity = SequenceMatcher(
                None, original, rendered, autojunk=False
            ).ratio()

            print(f"    Text similarity: {similarity:.2%}")
            preview_differences(original, rendered)

    print("\n" + "=" * 65)
    print(f"Posts examined: {len(posts)}")
    print(f"Matches:        {results['MATCH']}")
    print(f"Review needed:  {results['REVIEW']}")
    print(f"Failures:       {results['FAIL']}")

    if results["FAIL"] or results["REVIEW"]:
        print("\nAudit requires review.")
        return 1

    print("\nFINAL RENDERED FIDELITY: PASSED")
    return 0

if __name__ == "__main__":
    sys.exit(main())
