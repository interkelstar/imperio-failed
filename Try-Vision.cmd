@echo off
cd /d "%~dp0"
if not exist ".local\py\pythonw.exe" (
  echo Run Setup.ps1 and Setup-Agent.ps1 first.
  pause
  exit /b 1
)
start "" ".local\py\pythonw.exe" -X utf8 src\vision_check.py --window --price
