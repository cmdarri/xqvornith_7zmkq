#!/bin/sh
# Joins the two parts into the Couple studio v2 GLB (same folder). Byte-identical, nothing compressed.
cd "$(dirname "$0")" || exit 1
cat "Couple studio 2026-12-18 09-54 AM v2.glb.part1" "Couple studio 2026-12-18 09-54 AM v2.glb.part2" > "Couple studio 2026-12-18 09-54 AM v2.glb"
echo "Expected SHA-256: 1a4f5dcdd6d23b1417845dc813d3f5f1c61d3acc6c2b0debf5105de9dadfb2d0"
sha256sum "Couple studio 2026-12-18 09-54 AM v2.glb"
