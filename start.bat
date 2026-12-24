@echo off
rem Builds the dashboard and starts the project. Close this window to stop it.
cd /d "%~dp0"
if not exist frontend\node_modules call npm --prefix frontend install
call npm --prefix frontend run build || (pause & exit /b 1)
venv\Scripts\python.exe -m backend.run
pause
