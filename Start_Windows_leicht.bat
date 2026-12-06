@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt || goto fehler
py spiel.py --leicht || goto fehler
exit /b
:fehler
echo.
echo Es gab einen Fehler. Ist Python installiert?
pause
