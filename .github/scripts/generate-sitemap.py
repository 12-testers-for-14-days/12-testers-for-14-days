#!/usr/bin/env python3
"""Generate sitemap.xml from each page's canonical URL (extensionless).

Includes a page only if it has a <link rel="canonical"> and is not noindex
(redirect stubs and thank-you are excluded automatically).
lastmod = last commit date of the file (git log), falling back to file mtime.
Run from the repo root:  python3 .github/scripts/generate-sitemap.py
"""
import os
import re
import subprocess
import datetime
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = 'https://12testers14days.pro'


def lastmod_for(relpath):
    try:
        out = subprocess.check_output(
            ['git', 'log', '-1', '--format=%cI', '--', relpath],
            cwd=ROOT, text=True).strip()
        if out:
            return out[:10]
    except Exception:
        pass
    mtime = os.path.getmtime(os.path.join(ROOT, relpath))
    return datetime.datetime.fromtimestamp(mtime, datetime.timezone.utc).strftime('%Y-%m-%d')


def own_url(relpath):
    """The URL this file would have if it were canonical for itself."""
    if relpath == 'index.html':
        return '/'
    if relpath.endswith('/index.html'):
        return '/' + relpath[:-len('index.html')]
    return '/' + relpath[:-len('.html')]


def main():
    entries = []  # (loc, lastmod, is_own)
    for root, dirs, files in os.walk(ROOT):
        if '.git' in root:
            continue
        dirs[:] = [d for d in dirs if d != '.git']
        for name in files:
            if not name.endswith('.html'):
                continue
            full = os.path.join(root, name)
            rel = os.path.relpath(full, ROOT)
            with open(full, encoding='utf-8', errors='ignore') as fh:
                text = fh.read()
            m = re.search(r'<link rel="canonical" href="([^"]+)"', text)
            if not m:
                continue
            if re.search(r'<meta\s+name="robots"\s+content="[^"]*noindex', text):
                continue
            loc = m.group(1)
            own = BASE + own_url(rel)
            entries.append((loc, lastmod_for(rel), loc == own))
    # Dedupe by loc: a canonicalized page and its primary share one loc;
    # keep the primary (the file whose own URL equals the canonical).
    entries.sort(key=lambda e: (e[0], not e[2]))
    urls = []
    seen = set()
    for loc, lastmod, _own in entries:
        if loc in seen:
            continue
        seen.add(loc)
        urls.append((loc, lastmod))
    urls.sort()
    urlset = ET.Element('urlset', {'xmlns': 'http://www.sitemaps.org/schemas/sitemap/0.9'})
    for loc, lastmod in urls:
        url = ET.SubElement(urlset, 'url')
        ET.SubElement(url, 'loc').text = loc
        ET.SubElement(url, 'lastmod').text = lastmod
    ET.indent(urlset, space='')
    tree = ET.ElementTree(urlset)
    out = os.path.join(ROOT, 'sitemap.xml')
    tree.write(out, encoding='utf-8', xml_declaration=True)
    print(f'wrote {out}: {len(urls)} urls')


if __name__ == '__main__':
    main()
