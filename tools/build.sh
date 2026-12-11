#!/bin/sh
# Build the website into site/ from content/, templates/ and static/.
#
#   sh tools/build.sh
#
# The first run sets up tools/.venv with the Python packages listed in
# tools/requirements.txt (needs an internet connection once). Any options are
# passed on to tools/build.py, e.g.  sh tools/build.sh --scan-archive
set -eu
cd "$(dirname "$0")/.."
if [ ! -x tools/.venv/bin/python ]; then
    python3 -m venv tools/.venv
fi
if ! tools/.venv/bin/python -c "import jinja2, markdown, yaml" 2>/dev/null; then
    tools/.venv/bin/pip install -q --disable-pip-version-check -r tools/requirements.txt
fi
exec tools/.venv/bin/python tools/build.py "$@"
