# Editing the website

Everything the pages say is in the `content/` folder, in plain-text files.
Change a file, and the site is rebuilt from it:

- **On github.com:** open the file, click the pencil icon, edit, then
  **Commit changes**. The website updates itself a minute or two later.
- **On your own computer:** edit the file, run `sh tools/build.sh`, then
  `python3 tools/preview.py` and open http://localhost:8000 to check it (see
  [Building](#building) below).

| To change…                         | Edit                              | Format    |
|------------------------------------|-----------------------------------|-----------|
| Publications, talks, patents       | `content/publications.bib`        | BibTeX    |
| People                             | `content/people.yaml`             | YAML list |
| Research topics                    | `content/research.yaml`           | YAML list |
| Professional activities            | `content/professional.yaml`       | YAML list |
| Contact details                    | `content/contact.yaml`            | YAML      |
| Home page (name, photo, sentence)  | `content/home.md`                 | Markdown  |
| Biography, Teaching, PhD guide, …  | `content/pages/*.md`              | Markdown  |
| Archive file lists                 | `content/archive-files.yaml`      | YAML list |
| Menu, page titles, footer year     | `content/site.yaml`               | YAML      |
| Pictures and PDFs                  | `static/images/`, `static/resource/` | files  |
| Colours, fonts, spacing            | `static/css/style.css`            | CSS       |
| Header, menu and footer layout     | `templates/page.html`             | HTML      |

## Publications (`content/publications.bib`)

One BibTeX entry per item. Add a new one anywhere in the file: the pages sort
by date, newest first (by `year`, then `month`; entries without a month come
last in their year). You can paste an entry from Google Scholar and tidy it.
Example:

```bibtex
@article{2024-NPJ-body-composition,
  author  = {Qiao, C. and De Lucia Rolfe, E. and Cipolla, R.},
  title   = {Prediction of total and regional body composition from 3D body shape},
  journal = {npj Digital Medicine},
  volume  = {7},
  number  = {1},
  pages   = {298},
  year    = {2024},
  url     = {http://mi.eng.cam.ac.uk/~cipolla/publications/article/2024-Nature-3Dshape-body-composition.pdf}
}
```

- **Authors:** `Surname, Initials` joined by ` and `. They are shown as
  "C. Qiao, E. De Lucia Rolfe and R. Cipolla".
- **The key** after `{` (here `2024-NPJ-body-composition`) is only a name for
  the entry. It must be different from every other key.
- **`url`** makes the title a link (usually to the PDF).
- **`note`** adds a line in italics under the entry, e.g.
  `note = {(Best paper award, 2016)}`.
- **Accents:** write them BibTeX-style, e.g. `\'{e}` for é, `\"{o}` for ö, or
  type the letter itself.

Which page an entry appears on depends on its type:

| Type             | Use for                    | Shown on |
|------------------|----------------------------|----------|
| `@article`       | journal articles           | Journal Articles, Publications, All |
| `@inproceedings` | conference papers          | Conference Proceedings, Publications, All |
| `@book`          | books Roberto wrote        | Books, All |
| `@proceedings`   | books Roberto edited (`author` = the editors) | Books, All |
| `@incollection`  | chapters in edited books   | Other, Publications, All |
| `@phdthesis`     | dissertations              | Other, Publications, All |
| `@patent`        | patents                    | Other, All |
| `@talk`          | invited talks and keynotes (`conference`, `location`, `month`) | Invited Talks, All |
| `@award`         | research grants            | not shown (kept for the record) |

**Selected Papers:** add `keywords = {selected}` to an entry, and
optionally `image = {images/picture.jpg}` for the picture shown beside it
(put the picture in `static/images/`). Pictures appear only on the Selected
Papers page.

Fields used by each type, in the order they are shown:

- `@article`: author, title, journal, volume, number, pages, month, year, note
- `@inproceedings`: author, title, booktitle, location, month, editor, series,
  volume, pages, publisher, address, year, note
- `@talk`: author, title, conference, location, month, year, note
- `@book`, `@proceedings`: author, title, series, volume, number, pages,
  publisher, address, year, note
- `@incollection`: author, title, editor, booktitle, volume, pages, publisher,
  address, month, year, note
- `@phdthesis`: author, title, school, note, month, year
- `@patent`: author, title, number, month, note, year

## People (`content/people.yaml`)

A new PhD student (put the photo in `static/images/`):

```yaml
phd_students:
- name: Jane Smith
  photo: images/jane.jpg
  link: https://jane.example.org/
```

When they graduate, move them to `phd_graduates` (newest first):

```yaml
phd_graduates:
- name: Jane Smith
  year: 2029
  thesis: The title of the thesis
```

Sections: `research_staff`, `research_fellows`, `phd_students`,
`secretaries`, `phd_graduates`, `recent_postdocs` (with `institution`
instead of `thesis`) and `visitors`. A section with nobody in it is not shown.

## Lists in YAML: research, professional, contact

Each item starts with `- ` and its fields are indented by two spaces. Text
with a colon, or starting with `[`, goes in quotes. Links are written in
Markdown: `[text shown](https://address)`. For example, a professional
activity:

```yaml
- role: General Chair
  lines:
  - '[12th European Conference on Computer Vision](http://eccv2012.unifi.it/)'
  - Firenze, Italy, October 7-13, 2012
```

`role` is shown first, `text` (optional) continues on the same line, and each
of `lines` goes on a line of its own.

## Text pages (`content/home.md`, `content/pages/*.md`)

Markdown: `# Heading`, `## Smaller heading`, a blank line between paragraphs,
`- item` for a list, `1. item` for a numbered list, `**bold**`, `*italic*`,
`[link text](address)`. The file name is the page's address:
`pages/biography.md` becomes `biography.html`. The lines between `---` at the
top (if any) set the browser-tab title.

`pages/publications_impact.html` is kept exactly as it was written, in HTML.

## Building

On a Mac (Python 3 is already installed):

```bash
sh tools/build.sh
```

The first run downloads three small Python packages into `tools/.venv`. The
site appears in `site/`. To view it, run `python3 tools/preview.py` and open
http://localhost:8000 (Ctrl-C stops it). Links between pages leave out
".html" (robertocipolla.com/people), which this preview and GitHub both
understand; opening the files directly from Finder does not.

To refresh the Archive file lists from the archive folders on this computer:
`sh tools/build.sh --scan-archive`.

## How it fits together

- `tools/build.py` reads `content/`, lays it out with `templates/`, copies
  `static/` and writes `site/`.
- `tools/publications.py` reads the BibTeX file and formats the entries.
- `.github/workflows/pages.yml` runs the build on GitHub after every change
  and publishes `site/`.
- `tools/upload_archive.py` and `tools/rewrite_links.py` move the large
  archive files to the file host and point links at it (`FILES_BASE`).

The previous XML version of the site, with its full history, is kept in the
private repository robertocipolla-lab/roberto_website (tag `v2`).
