"""Stamp frontend asset links with a content hash (cache busting).

The static host lets browsers cache style.css and script.js for 4 hours, so after
a deploy returning visitors kept the old code with the new index.html. Linking
`script.js?v=<hash>` makes every content change a new URL.

Run after editing any asset:  python scripts/bump_asset_versions.py
tests/test_asset_versions.py fails when a link is stale.
"""
import hashlib
import re
from pathlib import Path

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
ASSETS = ("style.css", "route-view.js", "script.js")


def asset_version(name: str) -> str:
    # Normalize line endings so Windows (CRLF) and Linux (LF) checkouts agree
    content = (FRONTEND / name).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()[:10]


def link_pattern(name: str) -> re.Pattern:
    return re.compile(rf'((?:href|src)="{re.escape(name)})(?:\?v=[0-9a-f]+)?(")')


def stamp(html: str) -> str:
    for name in ASSETS:
        html = link_pattern(name).sub(rf"\g<1>?v={asset_version(name)}\g<2>", html)
    return html


def main() -> None:
    index = FRONTEND / "index.html"
    html = index.read_text(encoding="utf-8")
    stamped = stamp(html)
    if stamped != html:
        index.write_text(stamped, encoding="utf-8", newline="")
        print("Updated asset versions in frontend/index.html")
    else:
        print("Asset versions already up to date")


if __name__ == "__main__":
    main()
