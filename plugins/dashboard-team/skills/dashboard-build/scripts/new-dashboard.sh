#!/usr/bin/env bash
# Copies the starter dashboard into a folder. Never overwrites existing files.
# When the folder already has a data file (CSV, Excel, JSON), the starter's sample data is left out:
# move the export into raw/ and point scripts/build_data.py at it.
# Usage: new-dashboard.sh <dashboard folder>
set -euo pipefail
dest="${1:?usage: new-dashboard.sh <dashboard folder>}"
starter="$(cd "$(dirname "$0")/../assets/starter" && pwd)"
mkdir -p "$dest"
cp -rn "$starter/." "$dest/"
# Chart.js isn't stored in the public repo. Fetch the pinned version if it's missing, and check its hash.
chart="$dest/vendor/chart.umd.min.js"
chart_sha="aa7281a46b2bee72d57d87f710ff7d4e085b6c44681b0eb79556dd2513c96ea8"
if [ ! -f "$chart" ]; then
  mkdir -p "$dest/vendor"
  if curl -fsSL https://cdn.jsdelivr.net/npm/chart.js@4.6.3/dist/chart.umd.min.js -o "$chart" \
     && echo "$chart_sha  $chart" | sha256sum -c --status; then
    mkdir -p "$starter/vendor" && cp -n "$chart" "$starter/vendor/" 2>/dev/null || true
    echo "Downloaded Chart.js 4.6.3 (hash checked)."
  else
    rm -f "$chart"
    echo "Couldn't download Chart.js 4.6.3. Put chart.umd.min.js (v4.6.3) in $dest/vendor/ by hand." >&2
    exit 1
  fi
fi
if [ -n "$(find "$dest" -maxdepth 2 \( -name '*.csv' -o -name '*.xlsx' -o -name '*.json' \) -not -path "$dest/raw/sample.csv" -not -path "$dest/data/dashboard.json" -print -quit)" ]; then
  rm -f "$dest/raw/sample.csv" "$dest/data/dashboard.json"
  echo "Found your data file, so the starter's sample data was not kept. Move the export into raw/."
fi
echo "Starter copied to $dest:"
(cd "$dest" && find . -type f -not -path './.git/*' | sort)
