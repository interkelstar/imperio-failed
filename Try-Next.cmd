@echo off
cd /d "%~dp0"
if not exist ".local\py\pythonw.exe" goto incomplete
if not exist ".local\labels\onnx\model_quint8_avx2.onnx" goto incomplete
if not exist ".local\next-e5\model.onnx" goto incomplete
if not exist ".local\next-e5\tokenizer.json" goto incomplete
if not exist "%USERPROFILE%\.cache\lemonade\bin\flm\npu\flm.exe" goto incomplete
if not exist ".local\next-giga\model.safetensors" goto incomplete
start "" ".local\py\pythonw.exe" -X utf8 "src\next_app.py"
exit /b
:incomplete
echo Install the local speech and navigation models described in docs\next.md first.
pause
exit /b 1
