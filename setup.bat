@echo off
rem Double-click to set up the project (database + queries + QGIS map).
rem Pass options through, e.g.:  setup.bat -Server localhost   or   setup.bat -InstallQgis
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
echo.
pause
