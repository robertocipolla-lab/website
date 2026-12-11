#!/usr/bin/env python3
"""Show the built site on this computer, at http://localhost:8000 .

    python3 tools/preview.py            (after sh tools/build.sh)
    python3 tools/preview.py 8080       (another port)

Like GitHub Pages, it serves people.html for the address /people, so the
site's links (which leave out ".html") work here too. Stop it with Ctrl-C.
"""
import functools
import http.server
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        local = Path(super().translate_path(path))
        if not local.exists() and local.with_suffix(".html").is_file():
            return str(local.with_suffix(".html"))
        return str(local)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    handler = functools.partial(Handler, directory=str(SITE))
    with http.server.ThreadingHTTPServer(("localhost", port), handler) as server:
        print(f"Serving site/ at http://localhost:{port}  (Ctrl-C to stop)")
        server.serve_forever()
