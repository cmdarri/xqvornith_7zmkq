#!/bin/sh
# Joins the two parts into the podcast_room_v3 GLB (same folder). Byte-identical, nothing compressed.
cd "$(dirname "$0")" || exit 1
cat "podcast_room_v3.glb.part1" "podcast_room_v3.glb.part2" > "podcast_room_v3.glb"
echo "Expected SHA-256: 283e2193e80c057917c70de2cf4c0696310e249826f2849d3c711ece45b9efee"
sha256sum "podcast_room_v3.glb"
