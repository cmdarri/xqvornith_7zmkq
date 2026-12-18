@echo off
rem Joins the two parts into the Couple studio v2 GLB (same folder). Nothing is compressed; the result is byte-identical.
cd /d "%~dp0"
copy /b "Couple studio 2026-12-18 09-54 AM v2.glb.part1" + "Couple studio 2026-12-18 09-54 AM v2.glb.part2" "Couple studio 2026-12-18 09-54 AM v2.glb"
echo.
echo Expected SHA-256: 1a4f5dcdd6d23b1417845dc813d3f5f1c61d3acc6c2b0debf5105de9dadfb2d0
certutil -hash "Couple studio 2026-12-18 09-54 AM v2.glb" SHA256
pause
