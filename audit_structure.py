from pathlib import Path
from collections import defaultdict
import re
import sys
from urllib.parse import unquote

POSTS = Path("_posts")
SITE = Path("_site")

failures = []
warnings = []
permalinks = defaultdict(list)

def frontmatter(path):
    text = path.read_text(encoding="utf-8-sig")
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not match:
        return None

    fields = {}
    for line in match.group(1).splitlines():
        item = re.match(r"^([a-zA-Z_]\w*):\s*(.*?)\s*$", line)
        if item:
            fields[item.group(1)] = item.group(2).strip("'\"")
    return fields

posts = sorted(
    p for p in POSTS.iterdir()
    if p.suffix.lower() in (".html", ".md", ".markdown")
)

print(f"Posts found: {len(posts)}\n")

for post in posts:
    meta = frontmatter(post)
    issues = []

    if meta is None:
        failures.append(f"{post.name}: missing front matter")
        print(f"FAIL {post.name}: missing front matter")
        continue

    for key in ("layout", "title", "date", "permalink"):
        if not meta.get(key):
            issues.append(f"missing {key}")

    url = meta.get("permalink")

    if url:
        permalinks[url].append(post.name)

        if not url.startswith("/"):
            issues.append("permalink is not root-relative")

        if "?" in url or "#" in url:
            issues.append("permalink contains query or fragment")

        relative = unquote(url).lstrip("/")
        target = SITE / relative

        if url.endswith("/"):
            target = target / "index.html"
        elif not Path(relative).suffix:
            target = target / "index.html"

        if not target.is_file():
            issues.append(f"missing generated page: {target}")

    status = "FAIL" if issues else "PASS"

    print(f"{status} {post.name}")

    if issues:
        failures.extend(f"{post.name}: {x}" for x in issues)

for url, names in permalinks.items():
    if len(names) > 1:
        failures.append(
            f"Duplicate permalink {url}: {', '.join(names)}"
        )

if len(posts) != 15:
    warnings.append(
        f"Expected 15 posts, found {len(posts)}"
    )

print("\n" + "=" * 55)
print("ROUNDRECTS — STRUCTURAL AUDIT")
print("=" * 55)
print(f"Posts:               {len(posts)}")
print(f"Unique permalinks:   {len(permalinks)}")
print(f"Failures:            {len(failures)}")
print(f"Warnings:            {len(warnings)}")

for problem in failures:
    print("FAIL:", problem)

for warning in warnings:
    print("WARN:", warning)

if failures:
    sys.exit(1)
else:
    print("\nStructural audit PASSED.")
