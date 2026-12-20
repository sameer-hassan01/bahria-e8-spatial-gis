@echo off
rem Double-click to set up the PostgreSQL + PostGIS version (database + queries + QGIS map).
rem Pass options through, e.g.:  setup_postgres.bat -Password mypassword
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_postgres.ps1" %*
echo.
pause
