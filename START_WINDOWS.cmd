@echo off
setlocal
cd /d "%~dp0"
set "PATH=%CD%\runtime\py;%PATH%"
if not exist runtime\py\python.exe (
  echo Download the portable Windows ZIP from GitHub Releases.
  pause
  exit /b 1
)
runtime\py\python.exe -B -X utf8 market\launch.py --open
if errorlevel 1 pause
