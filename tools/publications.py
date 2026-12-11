"""Publications: read content/publications.bib and format the entries.

The formatting follows the old site's XSLT stylesheets exactly (names as
"R. Cipolla", bold titles linked to the PDF, journal in italics, ...), so the
pages look as they did. Which entry types go on which page is in PAGES below.
"""
import html
import re
import unicodedata
from pathlib import Path

# Page -> (heading, entry types shown). The heading of the overview page
# ("Publications") sits above the list rather than inside it.
PAGES = {
    "publications": ("Publications", ["article", "inproceedings", "phdthesis", "incollection"]),
    "publications_all": ("All Publications", None),  # None: every type
    "publications_books": ("Authored and Edited Books", ["proceedings", "book"]),
    "publications_arts": ("Journal Articles", ["article"]),
    "publications_procs": ("Conference Proceedings", ["inproceedings"]),
    "publications_talks": ("Invited Talks", ["talk"]),
    "publications_other": ("Book Contributions, Patents and Dissertations", ["patent", "phdthesis", "incollection"]),
    "publications_selected": ("Selected Publications", "selected"),  # keywords = {selected}
}

# BibTeX accents written in the entries, shown as the letter itself.
ACCENTS = [("\\'{c}", "c"), ("\\'{a}", "á"), ("\\'{e}", "é"), ("\\`{e}", "è"),
           ("\\c{c}", "ç"), ('\\"{o}', "ö"), ("{\\AA}", "Å"), ('\\"{u}', "ü")]


# ------------------------------------------------------------------ reading

def parse_bib(text):
    """A small BibTeX reader: @type{key, field = {value} or "value" or 123, ...}."""
    entries, i, n = [], 0, len(text)
    while True:
        at = text.find("@", i)
        if at < 0:
            return entries
        m = re.compile(r"@\s*(\w+)\s*\{\s*([^,\s]*)\s*,").match(text, at)
        if not m:
            raise ValueError(f"publications.bib: cannot read the entry starting at line {text.count(chr(10), 0, at) + 1}")
        etype, key, i = m.group(1).lower(), m.group(2), m.end()
        fields = {}
        while True:
            while i < n and text[i] in " \t\r\n,":
                i += 1
            if i < n and text[i] == "}":
                i += 1
                break
            fm = re.compile(r"([\w\-]+)\s*=\s*").match(text, i)
            if not fm:
                line = text.count("\n", 0, i) + 1
                raise ValueError(f"publications.bib line {line}: expected 'field = {{value}}' in entry {key}")
            name, i = fm.group(1).lower(), fm.end()
            if text[i] == "{":
                depth, start = 0, i
                while True:
                    if text[i] == "{":
                        depth += 1
                    elif text[i] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    i += 1
                value, i = text[start + 1:i], i + 1
            elif text[i] == '"':
                end = text.index('"', i + 1)
                value, i = text[i + 1:end], end + 1
            else:
                vm = re.compile(r"[^,}\s]+").match(text, i)
                value, i = vm.group(0), vm.end()
            fields[name] = " ".join(value.split())
        entries.append({"type": etype, "key": key, **fields})


def load(path: Path):
    return parse_bib(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------- formatting

# Other accents, as Google Scholar and others write them: {\'e}, \'{e}, \'e, ...
OTHER_ACCENT = re.compile(r"\{?\\([`'\"^~c])\s*\{?([A-Za-z])\}?\}?")
MARKS = {"'": "\u0301", "`": "\u0300", '"': "\u0308", "^": "\u0302", "~": "\u0303", "c": "\u0327"}


def accents(s):
    for tex, ch in ACCENTS:
        s = s.replace(tex, ch)
    s = OTHER_ACCENT.sub(lambda m: unicodedata.normalize("NFC", m.group(2) + MARKS[m.group(1)]), s)
    return s.replace("\\&", "&")


def esc(s):
    return html.escape(s, quote=False)


def _before(s, t):
    i = s.find(t)
    return s[:i] if i >= 0 else ""


def _after(s, t):
    i = s.find(t)
    return s[i + len(t):] if i >= 0 else ""


def names(author):
    """'Cipolla, R. and Giblin, P. J.' -> 'R. Cipolla and P. J. Giblin' (as the old site did)."""
    a = accents(author)
    if " and " not in author:
        return _after(a, ", ") + " " + _before(a, ", ")
    out = _after(_before(a, " and "), ", ") + " " + _before(a, ", ")
    rest = _after(a, " and ")
    while " and " in rest:
        out += ", " + _after(_before(rest, " and "), ", ") + " " + _before(rest, ", ")
        rest = _after(rest, " and ")
    return out + " and " + _after(rest, ", ") + " " + _before(rest, ", ")


def has_url(e):
    return bool(e.get("url")) and e["url"] != "unknown"


def linked(e, inner):
    return f'<a href="{html.escape(e["url"])}">{inner}</a>' if has_url(e) else inner


def picture(e, show_images):
    if not (show_images and e.get("image")):
        return ""
    img = f'<img src="{html.escape(e["image"])}" width="{100 if e["type"] == "book" else 150}">'
    return img if e["type"] == "book" else linked(e, img)


# Field order per entry type, as on the old site.
ORDER = {
    "book": ["author", "title", "series", "pages", "publisher", "address", "year", "note"],
    "proceedings": ["author", "title", "series", "volume", "number", "pages", "publisher", "address", "year", "note"],
    "article": ["author", "title", "journal", "volume", "number", "pages", "month", "year", "note"],
    "inproceedings": ["author", "title", "booktitle", "location", "month", "editor", "series", "volume",
                      "pages", "publisher", "address", "year", "note"],
    "incollection": ["author", "title", "editor", "booktitle", "volume", "pages", "publisher", "address",
                     "month", "year", "note"],
    "talk": ["author", "title", "conference", "location", "month", "year", "note"],
    "award": ["author", "title", "researchboard", "amount", "month", "year", "note"],
    "phdthesis": ["author", "title", "school", "note", "month", "year"],
    "patent": ["author", "title", "number", "month", "note", "year"],
}


def field(e, name):
    t, v = e["type"], e[name]
    if name == "author":
        return esc(names(v)) + ".<br>"
    if name == "title":
        title = linked(e, esc(accents(v)))
        if t in ("book", "proceedings"):
            return f"<b><i>{title}</i></b>.<br>"
        return f"<b>{title}</b>" + (",<br>" if t == "award" else ".<br>")
    v = esc(v)
    if name == "journal":
        return f"<i>{v}</i>, "
    if name == "booktitle":
        return f" In <i>{esc(accents(e['booktitle']))}</i>, " if t == "inproceedings" else f"<i>{v}</i>, "
    if name == "editor":
        ed = esc(accents(e["editor"]))
        return f" Edited by {ed}, " if t == "inproceedings" else f" In {ed}, editors, "
    if name == "volume":
        if t == "inproceedings":
            return f"volume {v}, "
        if "number" not in e:
            return v + (":" if "pages" in e else ", ")
        return v
    if name == "number":
        if t in ("article", "inproceedings"):
            return f"({v})" + (":" if "pages" in e else ", ")
        return f"{v}, "
    if name == "pages":
        return f"pages {v}, " if t == "inproceedings" else f"{v}, "
    if name == "month":
        if t == "patent":
            return f"{v}, "
        if t in ("talk", "phdthesis", "inproceedings"):
            return f"({v}) "
        return f"{v} "
    if name == "year":
        return f"{v}. "
    if name == "location":
        return f"{v}, " if t == "talk" else f"{v} "
    if name == "note":
        return f"{v}, " if t in ("phdthesis", "patent") else f"<br><i>{v}</i>. "
    return f"{v}, "  # series, publisher, address, school, conference, researchboard, amount


def entry_html(e, show_images):
    body = "".join(field(e, f) for f in ORDER[e["type"]] if f in e)
    return (f'<tr>\n<td valign="top">{picture(e, show_images)}</td>\n'
            f'<td width="100%" valign="top">{body}</td>\n</tr>')


def year_number(e):
    try:
        return int(e.get("year", ""))
    except ValueError:
        return None  # e.g. "1995-1997": not listed, as on the old site


MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]


def month_number(e):
    """1-12 for a month name or its first three letters ("Sep"); 0 otherwise.

    Patents' "Filed September 1993" is a filing date, not the publication
    month, so it doesn't count.
    """
    m = e.get("month", "").strip().lower()
    for i, name in enumerate(MONTHS, 1):
        if m == name or m == name[:3]:
            return i
    return 0


def date_order(e):
    """Newest first: by year, then month; entries without a month come last
    in their year. Same date: by first author, then title."""
    return (-year_number(e), -month_number(e), e.get("author", ""), e.get("title", ""))


def page_html(entries, slug):
    heading, kinds = PAGES[slug]
    if kinds == "selected":
        chosen = [e for e in entries if "selected" in e.get("keywords", "").split(",")]
    else:
        chosen = [e for e in entries if kinds is None or e["type"] in kinds]
    chosen = [e for e in chosen if year_number(e) is not None]
    chosen.sort(key=date_order)
    show_images = slug == "publications_selected"

    groups = []
    for e in chosen:
        y = year_number(e)
        label = str(y) if y >= 1990 else "Before 1990"
        if not groups or groups[-1][0] != label:
            groups.append((label, []))
        groups[-1][1].append(e)

    parts = []
    for label, group in groups:
        anchor = label if label[0].isdigit() else "before1990"
        rows = "\n".join(entry_html(e, show_images) for e in group)
        parts.append(f'<a name="{anchor}"><h2>{label}</h2></a>'
                     f'<table cellpadding="0" cellspacing="10" border="0">\n{rows}\n</table>')
    inner = "\n".join(parts)
    if slug == "publications":
        return (f"<h1>{heading}</h1>\n"
                f'<table width="100%" cell-padding="0" cell-spacing="0" border="0">\n<tr><td>\n'
                f"{inner}\n</td></tr>\n</table>")
    return (f'<table width="100%" cell-padding="0" cell-spacing="0" border="0">\n<tr><td>\n'
            f"<h1>{heading}</h1>\n{inner}\n</td></tr>\n</table>")
