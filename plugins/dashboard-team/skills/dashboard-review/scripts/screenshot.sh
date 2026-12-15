#!/usr/bin/env bash
# Opens the dashboard in headless Chrome, Chromium or Edge: screenshots every page and every filter value,
# and reports console messages and blank panels. See screenshot.py for details.
# Usage: screenshot.sh <dashboard folder> <output folder>
set -euo pipefail
exec python3 "$(dirname "$0")/screenshot.py" "$@"
