#!/usr/bin/env python3
"""RoundRects generated-site integrity audit. Read-only; standard library only.

Run after `bundle exec jekyll build` from the repository root.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import sys

ROOT = Path.cwd()
SITE = ROOT / '_site'
MANIFEST = ROOT / 'assets/images/archive/manifest.json'
OUTPUT = ROOT / 'audit_site_report.txt'

issues: list[str] = []
warnings: list[str] = []
external: set[tuple[str, str]] = set()
counts: Counter = Counter()


def fail(where: str, message: str):
    issues.append(f'FAIL {where}: {message}')


def warn(where: str, message: str):
    warnings.append(f'WARN {where}: {message}')


def target_for(url: str, document: Path) -> tuple[Path | None, str]:
    """Resolve same-site local URL; return (target file, fragment)."""
    parsed = urlsplit(url.strip())
    if parsed.scheme or parsed.netloc or url.startswith('//'):
        return None, ''
    if not parsed.path and not parsed.fragment:
        return None, ''
    if parsed.path.startswith('/'):
        rel = unquote(parsed.path).lstrip('/')
        candidate = SITE / rel
    elif parsed.path:
        candidate = document.parent / unquote(parsed.path)
    else:
        candidate = document

    # Prevent arbitrary filesystem traversal, even if a link contains ../.
    normalized = candidate.resolve(strict=False)
    try:
        normalized.relative_to(SITE.resolve())
    except ValueError:
        fail(str(document.relative_to(SITE)), f'local URL escapes site: {url}')
        return None, ''

    if normalized.is_dir() or parsed.path.endswith('/'):
        normalized /= 'index.html'
    elif not normalized.exists() and not normalized.suffix:
        normalized /= 'index.html'
    return normalized, unquote(parsed.fragment)


class SiteParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.references: list[tuple[str, str, str]] = []
        self.ids: set[str] = set()
        self.favicons: list[str] = []

    def handle_starttag(self, tag, attributes):
        attr = dict(attributes)
        if attr.get('id'):
            self.ids.add(attr['id'])
        if tag == 'a' and attr.get('name'):
            self.ids.add(attr['name'])
        if tag == 'link' and 'icon' in attr.get('rel', '').lower().split():
            if attr.get('href'):
                self.favicons.append(attr['href'])
        for name in ('href', 'src', 'poster'):
            if attr.get(name) and (name != 'href' or tag in ('a', 'link', 'area')):
                self.references.append((tag, name, attr[name]))
        if attr.get('srcset'):
            for choice in attr['srcset'].split(','):
                url = choice.strip().split()[0] if choice.strip() else ''
                if url:
                    self.references.append((tag, 'srcset', url))


def check_manifest():
    if not MANIFEST.is_file():
        fail('archive', f'manifest missing: {MANIFEST.relative_to(ROOT)}')
        return
    try:
        data = json.loads(MANIFEST.read_text(encoding='utf-8'))
        records = data['images']
        if not isinstance(records, list):
            raise ValueError('images must be a list')
    except (OSError, ValueError, KeyError) as err:
        fail('archive', f'cannot read manifest: {err}')
        return
    for record in records:
        for kind in ('embedded', 'linked'):
            item = record.get(kind)
            if not item:
                continue
            counts['archive_versions'] += 1
            relative = Path(item['path'].lstrip('/'))
            for prefix, destination in (('source', ROOT / relative), ('built', SITE / relative)):
                if not destination.is_file():
                    fail('archive', f'{prefix} file missing: {relative}')
                    continue
                blob = destination.read_bytes()
                if len(blob) != int(item['bytes']):
                    fail('archive', f'{prefix} length mismatch: {relative}')
                if sha256(blob).hexdigest().lower() != item['sha256'].lower():
                    fail('archive', f'{prefix} SHA-256 mismatch: {relative}')
    counts['archive_images'] = len(records)


def main():
    if not SITE.is_dir():
        print('FAIL: _site directory missing. Run bundle exec jekyll build first.')
        return 1

    pages = sorted(SITE.rglob('*.html'))
    parsed: dict[Path, SiteParser] = {}
    for page in pages:
        parser = SiteParser()
        try:
            parser.feed(page.read_text(encoding='utf-8'))
            parsed[page.resolve()] = parser
        except (UnicodeError, OSError, ValueError) as exc:
            fail(str(page.relative_to(SITE)), f'cannot parse: {exc}')
    counts['html_pages'] = len(parsed)

    for page, parser in parsed.items():
        here = str(page.relative_to(SITE))
        for tag, attr, url in parser.references:
            url = url.strip()
            if not url or url.startswith(('#',)) and url == '#':
                continue
            if url.lower().startswith(('mailto:', 'tel:', 'javascript:', 'data:')):
                continue
            parts = urlsplit(url)
            if parts.scheme in ('http', 'https') or parts.netloc:
                external.add((here, url))
                counts['external_refs'] += 1
                if 'blogger.googleusercontent.com' in parts.netloc.lower():
                    fail(here, f'Blogger-hosted dependency remains: {url}')
                continue
            if parts.scheme:
                warn(here, f'unusual URL scheme: {url}')
                continue
            counts['local_refs'] += 1
            target, fragment = target_for(url, page)
            if target is None:
                continue
            if not target.is_file():
                fail(here, f'missing local target ({tag} {attr}): {url}')
                continue
            if fragment and target.suffix.lower() == '.html':
                target_parser = parsed.get(target.resolve())
                if target_parser and fragment not in target_parser.ids:
                    warn(here, f'fragment not found in {target.relative_to(SITE)}: #{fragment}')

    check_manifest()
    root_page = parsed.get((SITE / 'index.html').resolve())
    if root_page is None:
        fail('favicon', 'no generated _site/index.html for favicon check')
    elif not root_page.favicons:
        warn('favicon', 'home page has no explicit <link rel="icon">; browser fallback is not guaranteed')
    else:
        counts['favicon_links'] = len(root_page.favicons)
        for href in root_page.favicons:
            target, _ = target_for(href, SITE / 'index.html')
            if target is None:
                warn('favicon', f'external favicon: {href}')
            elif not target.is_file():
                fail('favicon', f'linked favicon missing: {href}')

    if (SITE / 'favicon.ico').is_file() and not (root_page and root_page.favicons):
        warn('favicon', '/favicon.ico exists but no explicit favicon link is declared')

    report = [
        'ROUNDRECTS — ASSET AND LINK PREFLIGHT',
        f'HTML pages examined: {counts["html_pages"]}',
        f'Local references checked: {counts["local_refs"]}',
        f'External references inventoried: {counts["external_refs"]}',
        f'Archived image records: {counts["archive_images"]}',
        f'Archived image versions SHA-256 checked (source + built): {counts["archive_versions"]}',
        f'Failures: {len(issues)}',
        f'Warnings: {len(warnings)}',
        '',
        *issues,
        *warnings,
        '',
        'EXTERNAL LINKS (INVENTORY ONLY; NOT TESTED OVER NETWORK)',
        *(f'{page}  ->  {url}' for page, url in sorted(external)),
        '',
    ]
    OUTPUT.write_text('\n'.join(report), encoding='utf-8')
    print('\n'.join(report[:8]))
    for item in issues + warnings:
        print(item)
    print(f'\nFull report: {OUTPUT.relative_to(ROOT)}')
    return 1 if issues else 0


if __name__ == '__main__':
    sys.exit(main())
