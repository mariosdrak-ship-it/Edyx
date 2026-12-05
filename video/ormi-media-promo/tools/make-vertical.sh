#!/usr/bin/env bash
# Generates ../ormi-media-promo-vertical: the same scenes mounted on a 1080×1920 root.
# Scenes adapt through their @media (orientation: portrait) rules; the map uses its portrait bake.
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
out="$here/../ormi-media-promo-vertical"
rm -rf "$out"; mkdir -p "$out"
cp -r "$here/assets" "$here/compositions" "$out/"
cp "$here/hyperframes.json" "$out/"
cp "$here/tools/vertical-index.html" "$out/index.html"
sed -i 's/data-width="1920" data-height="1080"/data-width="1080" data-height="1920"/' "$out"/compositions/*.html
printf '{\n  "id": "ormi-media-promo-vertical",\n  "name": "ormi-media-promo-vertical"\n}\n' > "$out/meta.json"
echo "$out"
