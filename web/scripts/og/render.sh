#!/usr/bin/env bash
# Render the social share cards (Open Graph, 1200×630) for both languages with headless Chrome.
#   card.html  the design (text per language via ?lang=)
#   map.jpg    a label-free capture of the hex map of Spain
# Output: web/public/og-es.png and web/public/og-en.png (served at /og-es.png, /og-en.png).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="$here/../../public"
chrome="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
for lang in es en; do
  "$chrome" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
    --window-size=1200,630 --virtual-time-budget=2000 \
    --screenshot="$out/og-$lang.png" "file://$here/card.html?lang=$lang" >/dev/null 2>&1
  echo "wrote $out/og-$lang.png"
done
