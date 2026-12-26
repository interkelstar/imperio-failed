@echo off
cd /d "%~dp0"
if not exist ".local\py\pythonw.exe" goto incomplete
if not exist ".local\small\model.bin" goto incomplete
if not exist ".local\next-giga\model.safetensors" goto incomplete
start "" ".local\py\pythonw.exe" -X utf8 "src\next_app.py"
exit /b
:incomplete
echo Install the local speech dependencies described in docs\next.md first.
pause
exit /b 1
