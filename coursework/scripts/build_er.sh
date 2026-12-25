#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Mermaid CLI renders the ER diagram as PDF.
# For containers: pass --puppeteerConfigFile with no-sandbox options if needed.
"${MMDC:-mmdc}" -i docs/er_diagram.mmd -o docs/er_diagram.pdf -b white -w 3200 --pdfFit "$@"
