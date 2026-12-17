@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Copy the files into the configured Irodori-TTS root folder.
    pause
    exit /b 1
)
set "MIRAI_IRODORI_PRELOAD=true"
set "MIRAI_IRODORI_HF_CHECKPOINT=dena-ai/Irodori-TTS-v4.1-Small-PDD-4step"
set "MIRAI_IRODORI_REVISION=9bde6eee37bb859446b5d8c6e1b1865b56b9df56"
echo Starting MiRaiHead PDD 4-step server...
".venv\Scripts\python.exe" -u mirai_server.py
set "rc=%errorlevel%"
if not "%rc%"=="0" pause
exit /b %rc%
