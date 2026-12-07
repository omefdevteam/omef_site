#!/usr/bin/env python3
"""Lightweight QA check for the static site.

Fails if any HTML page references a local file (page, image, CSS, JS)
that does not exist in the repository.
"""
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
ATTR_RE = re.compile(r'''(?:href|src)\s*=\s*["']([^"']+)["']''', re.IGNORECASE)
SKIP_SCHEMES = ("http", "https", "mailto", "tel", "data", "javascript")

# Clean URLs handled by .htaccess rewrites (e.g. /privacy -> privacy.html)
def resolves(target: Path) -> bool:
    if target.exists():
        return True
    if target.suffix == "" and target.with_suffix(".html").exists():
        return True
    return False

errors = []
pages = sorted(ROOT.glob("*.html"))
if not pages:
    print("No HTML pages found.")
    sys.exit(1)

for page in pages:
    html = page.read_text(encoding="utf-8", errors="replace")
    for ref in ATTR_RE.findall(html):
        ref = ref.strip()
        if not ref or ref.startswith("#") or "{" in ref:
            continue
        parsed = urlparse(ref)
        if parsed.scheme in SKIP_SCHEMES or ref.startswith("//"):
            continue
        path = unquote(parsed.path)
        if not path:
            continue
        base = ROOT if path.startswith("/") else page.parent
        target = (base / path.lstrip("/")).resolve()
        if path.endswith("/"):
            target = target / "index.html"
        if not resolves(target):
            errors.append(f"{page.name}: missing '{ref}'")

if errors:
    print(f"Found {len(errors)} broken local reference(s):")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)

print(f"OK: {len(pages)} pages checked, no broken local references.")
