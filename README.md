# Professor Roberto Cipolla's website

Source of the website of Roberto Cipolla, Professor of Information Engineering
at the University of Cambridge.

- `content/`: what the pages say (publications in BibTeX, people and lists in
  YAML, text pages in Markdown). See [EDITING.md](EDITING.md) for how to edit.
- `templates/`, `static/`: page layout, style sheet, pictures and PDFs.
- `tools/build.py`: builds the site into `site/` (`sh tools/build.sh`).

GitHub publishes the site automatically after every change to `main`
(`.github/workflows/pages.yml`).
