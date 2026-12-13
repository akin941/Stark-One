#!/usr/bin/env bash
# Renders docs/bringup/kit/wiring.html to docs/bringup/kit/wiring.pdf with headless
# Google Chrome (STARK-1604, ADR-0045). The HTML is self-contained: no network access.
#
# Usage:  scripts/render_kit_pdf.sh
#         CHROME=/path/to/chrome scripts/render_kit_pdf.sh
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
SRC="${REPO}/docs/bringup/kit/wiring.html"
OUT="${REPO}/docs/bringup/kit/wiring.pdf"

if [[ ! -x "${CHROME}" ]]; then
    echo "ERROR: Chrome not found at '${CHROME}'; set CHROME to its executable." >&2
    exit 1
fi

# NOTE: file:// URLs need spaces percent-encoded; the repo path contains one.
URL="file://${SRC// /%20}"

"${CHROME}" --headless=new --disable-gpu --no-pdf-header-footer \
    --print-to-pdf="${OUT}" "${URL}"

echo "wrote ${OUT}"
