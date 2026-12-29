#!/bin/sh
# Joins the two parts into the podcast_room_v4 GLB (same folder). Byte-identical, nothing compressed.
cd "$(dirname "$0")" || exit 1
cat "podcast_room_v4.glb.part1" "podcast_room_v4.glb.part2" > "podcast_room_v4.glb"
echo "Expected SHA-256: 1d0ca35be1c22a2d9de37d13ad4603ea36f4dacaa6cb6c4bf3ddbc400508492a"
sha256sum "podcast_room_v4.glb"
