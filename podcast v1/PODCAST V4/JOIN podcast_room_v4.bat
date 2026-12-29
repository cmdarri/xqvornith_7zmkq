@echo off
rem Joins the two parts into the podcast_room_v4 GLB (same folder). Nothing is compressed; the result is byte-identical.
cd /d "%~dp0"
copy /b "podcast_room_v4.glb.part1" + "podcast_room_v4.glb.part2" "podcast_room_v4.glb"
echo.
echo Expected SHA-256: 1d0ca35be1c22a2d9de37d13ad4603ea36f4dacaa6cb6c4bf3ddbc400508492a
certutil -hash "podcast_room_v4.glb" SHA256
pause
