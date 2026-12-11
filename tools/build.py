#!/usr/bin/env python3
"""Build the website into site/ from content/, templates/ and static/.

    content/    what the pages say (see EDITING.md)
    templates/  page layout (header, menu, footer) and the layout of the
                people, research, professional, contact and archive pages
    static/     style sheet, pictures, PDFs and the tab icon, copied as they are

Run from anywhere:
    tools/.venv/bin/python tools/build.py

Options:
    --scan-archive   refresh content/archive-files.yaml from the archive
                     folders on this computer first
    --files-base URL point links to files on the old Cambridge server at a
                     new file host (also read from the FILES_BASE setting)
"""
import argparse
import datetime
import hashlib
import html
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

import jinja2
import markdown
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publications  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
TEMPLATES = ROOT / "templates"
STATIC = ROOT / "static"
SITE = ROOT / "site"
OLD_BASE = "http://mi.eng.cam.ac.uk/~cipolla/"


# ------------------------------------------------------------------- helpers

def read_yaml(name):
    return yaml.safe_load((CONTENT / name).read_text(encoding="utf-8"))


def md_block(text):
    return markdown.markdown(text, extensions=["attr_list"], output_format="html")


def md_inline(text):
    """One line of Markdown (links, bold, italic) without the surrounding <p>."""
    out = md_block(str(text))
    return re.sub(r"^<p>(.*)</p>$", r"\1", out, flags=re.S)


def read_markdown(path):
    """(front matter dict, body text) from a Markdown file."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if m:
        return yaml.safe_load(m.group(1)) or {}, text[m.end():]
    return {}, text


def first_h1(content):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", content, re.S)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).split()) if m else ""


env = jinja2.Environment(loader=jinja2.FileSystemLoader(TEMPLATES), autoescape=False,
                         undefined=jinja2.StrictUndefined, keep_trailing_newline=False)
env.filters["inline_md"] = md_inline
env.filters["urlquote"] = quote


# ------------------------------------------------------------------- the site

class Site:
    def __init__(self):
        self.cfg = read_yaml("site.yaml")
        self.css_version = hashlib.md5((STATIC / "css" / "style.css").read_bytes()).hexdigest()[:8]
        now = str(datetime.date.today().year)
        start = str(self.cfg["copyright_from"])
        self.years = now if start == now else f"{start}–{now}"
        self.written = []

    def menu_for(self, slug):
        items = []
        for item in self.cfg["menu"]:
            page = item["page"]
            active = slug == page or slug in item.get("also", []) or slug.startswith(page + "_")
            items.append({"label": item["label"], "page": page, "active": active})
        return items

    def write(self, slug, content, title=None):
        if slug == "index":
            tab = self.cfg["home_title"]
        else:
            name = title or first_h1(content)
            tab = f"{name} | {self.cfg['site_name']}" if name else self.cfg["site_name"]
        submenu = None
        if slug.startswith("publications"):
            submenu = [{**i, "active": i["page"] == slug} for i in self.cfg["publications_menu"]]
        out = env.get_template("page.html").render(
            site=self.cfg, title=html.escape(tab, quote=False), css_version=self.css_version,
            menu=self.menu_for(slug), submenu=submenu, page_class=f"page-{slug.split('_')[0]}",
            content=content.strip("\n"), copyright_years=self.years)
        (SITE / f"{slug}.html").write_text(out + "\n", encoding="utf-8")
        self.written.append(slug)

    def redirect(self, slug, target):
        (SITE / f"{slug}.html").write_text(
            '<!DOCTYPE html>\n<html lang="en-GB">\n<head>\n  <meta charset="utf-8">\n'
            f'  <meta http-equiv="refresh" content="0; url={target}">\n'
            f'  <link rel="canonical" href="{target}">\n'
            '  <title>Roberto Cipolla</title>\n</head>\n<body>\n'
            f'  <p>This page has moved to <a href="{target}">{target}</a>.</p>\n'
            '</body>\n</html>\n', encoding="utf-8")
        self.written.append(slug)


LOCAL_PAGE = re.compile(r'((?:href="|url=))([A-Za-z0-9_\-]+)\.html(?=[#"])')


def clean_links():
    """Link to pages without ".html": robertocipolla.com/people, and the home
    page as robertocipolla.com/ . GitHub Pages serves people.html for /people;
    the old .html addresses keep working too. Content may use either form."""
    pages = {p.stem for p in SITE.glob("*.html")}

    def clean(m):
        prefix, slug = m.group(1), m.group(2)
        if slug not in pages:
            return m.group(0)
        return prefix + ("./" if slug == "index" else slug)

    for page in SITE.glob("*.html"):
        text = page.read_text(encoding="utf-8")
        new = LOCAL_PAGE.sub(clean, text)
        if new != text:
            page.write_text(new, encoding="utf-8")


def build():
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(STATIC, SITE, ignore=shutil.ignore_patterns(".DS_Store", "Thumbs.db"))
    site = Site()

    # Home page
    front, body = read_markdown(CONTENT / "home.md")
    site.write("index", env.get_template("home.html").render(page={**front, "body": md_block(body)}))

    # Text pages: content/pages/*.md (Markdown) and *.html (kept as written)
    for path in sorted((CONTENT / "pages").iterdir()):
        if path.suffix == ".md":
            front, body = read_markdown(path)
            site.write(path.stem, md_block(body), front.get("title"))
        elif path.suffix == ".html":
            site.write(path.stem, path.read_text(encoding="utf-8"))

    # Pages laid out from data
    for slug in ["people", "research", "professional", "contact"]:
        site.write(slug, env.get_template(f"{slug}.html").render(data=read_yaml(f"{slug}.yaml")),
                   "Contact" if slug == "contact" else None)

    # Publications
    entries = publications.load(CONTENT / "publications.bib")
    for slug in publications.PAGES:
        site.write(slug, publications.page_html(entries, slug))

    # Archive file lists
    for folder in read_yaml("archive-files.yaml")["folders"]:
        base = OLD_BASE + folder["path"] + "/"
        site.write(folder["id"], env.get_template("archive_list.html").render(folder=folder, base=base))

    for slug, target in site.cfg.get("redirects", {}).items():
        site.redirect(slug, target)

    clean_links()

    print(f"Built {len(site.written)} pages into {SITE.relative_to(ROOT)}/ "
          f"({len(entries)} publications)", flush=True)


# --------------------------------------------------------------- archive scan

ARCHIVE_FOLDERS = {  # page id -> folders on this computer
    "archive_presentations": ["Presentations-Archive"],
    "archive_public_understanding": ["Public-Understanding-Archive"],
    "archive_publications": ["Publications-Archive/publications", "Cambridge-Server-Copy/publications"],
}


def scan_archive():
    """Refresh the file lists in content/archive-files.yaml from the folders here."""
    path = CONTENT / "archive-files.yaml"
    text = path.read_text(encoding="utf-8")
    header = "".join(line + "\n" for line in text.splitlines() if line.startswith("#"))
    data = yaml.safe_load(text)
    skip = {".DS_Store", "Thumbs.db"}

    def names_in(dirs):
        return sorted({p.name for d in dirs if d.is_dir() for p in d.iterdir()
                       if p.is_file() and p.name not in skip and not p.name.startswith(".")})

    for folder in data["folders"]:
        dirs = [ROOT / d for d in ARCHIVE_FOLDERS[folder["id"]]]
        if not any(d.is_dir() for d in dirs):
            sys.exit(f"--scan-archive: folders {ARCHIVE_FOLDERS[folder['id']]} not found here")
        if "groups" in folder:
            groups = sorted({g.name for d in dirs if d.is_dir() for g in d.iterdir() if g.is_dir()})
            folder["groups"] = {g: names_in([d / g for d in dirs]) for g in groups}
            folder["groups"] = {g: n for g, n in folder["groups"].items() if n}
        else:
            folder["files"] = names_in(dirs)
    path.write_text(header + "\n" + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=10000),
                    encoding="utf-8")
    print(f"Refreshed {path.relative_to(ROOT)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scan-archive", action="store_true")
    parser.add_argument("--files-base", default=os.environ.get("FILES_BASE", ""))
    args = parser.parse_args()
    if args.scan_archive:
        scan_archive()
    build()
    if args.files_base:
        subprocess.run([sys.executable, str(ROOT / "tools" / "rewrite_links.py"), args.files_base], check=True)
