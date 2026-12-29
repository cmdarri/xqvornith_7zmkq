@echo off
rem Joins the two parts into the podcast_room_v4 GLB (same folder). Nothing is compressed; the result is byte-identical.
cd /d "%~dp0"
copy /b "podcast_room_v4.glb.part1" + "podcast_room_v4.glb.part2" "podcast_room_v4.glb"
echo.
echo Expected SHA-256: 283e2193e80c057917c70de2cf4c0696310e249826f2849d3c711ece45b9efee
certutil -hash "podcast_room_v4.glb" SHA256
pause
