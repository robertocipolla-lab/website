#!/usr/bin/env python3
"""Point links to files on the old Cambridge server at the new file host.

Run after the build (tools/build.py does this when FILES_BASE is set):

    python3 tools/rewrite_links.py https://files.robertocipolla.com

A link such as
    http://mi.eng.cam.ac.uk/~cipolla/publications/article/2021-RA-....pdf
becomes
    https://files.robertocipolla.com/publications/article/2021-RA-....pdf

The files were uploaded with the same paths (tools/upload_archive.py), so only
the start of the address changes. Only links to files under publications/,
archive/ and lectures/ are changed. Links to folders (ending in /) and to old
web pages are left alone and listed, as they have no file to point to.

With --check, every rewritten link is also checked against the files the
upload script would put in the bucket, and links with no matching file are
listed.
"""
import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OLD = re.compile(r'(?P<attr>(?:href|src)=")https?://(?:mi|www|svr-www)\.eng\.cam\.ac\.uk/~cipolla/(?P<path>[^"#?]*)(?P<rest>[^"]*)"')
FILE_AREAS = ("publications/", "archive/", "lectures/")
# The server showed the same files at archive/Publications/ and publications/;
# they are stored once, under publications/.
ALIASES = {"archive/Publications/": "publications/"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base", help="new file host, e.g. https://files.robertocipolla.com")
    parser.add_argument("--check", action="store_true", help="report links with no matching uploaded file")
    args = parser.parse_args()
    base = args.base.rstrip("/")

    keys = None
    if args.check:
        sys.path.insert(0, str(ROOT / "tools"))
        from upload_archive import plan
        keys = {key for _, key in plan()}

    changed, kept, no_file = 0, set(), set()

    def replace(m):
        nonlocal changed
        path = m["path"]
        if not path.startswith(FILE_AREAS) or path.endswith("/") or not path:
            kept.add(m.group(0)[len(m["attr"]):-1])
            return m.group(0)
        for old, new in ALIASES.items():
            if path.startswith(old):
                path = new + path[len(old):]
        if keys is not None and unquote(path) not in keys:
            no_file.add(path)
        changed += 1
        return f'{m["attr"]}{base}/{path}{m["rest"]}"'

    for page in sorted(SITE.glob("*.html")):
        text = page.read_text(encoding="utf-8")
        new = OLD.sub(replace, text)
        if new != text:
            page.write_text(new, encoding="utf-8")

    print(f"Pointed {changed} links at {base}/")
    if kept:
        print(f"Left {len(kept)} links to the old server unchanged (folders or old pages):")
        for link in sorted(kept):
            print("   ", link)
    if no_file:
        print(f"{len(no_file)} links have no matching file in the upload:")
        for path in sorted(no_file):
            print("   ", path)


if __name__ == "__main__":
    main()
