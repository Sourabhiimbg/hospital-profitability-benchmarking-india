@echo off
REM Preview the project website locally.
REM Double-click this file, or run  .\preview_site.bat  in the VS Code terminal.
REM Close this window (or press Ctrl+C) to stop the server.

cd /d "%~dp0"

echo Rebuilding docs\data.js from the clean data...
python scripts\build_site_data.py
if errorlevel 1 (
  echo.
  echo Build failed - see the message above.
  pause
  exit /b 1
)

echo.
echo Starting the site at http://localhost:8000/
start "" cmd /c "timeout /t 2 >nul & start http://localhost:8000/"
cd docs
python -m http.server 8000
