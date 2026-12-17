@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Copy the files into the configured Irodori-TTS root folder.
    pause
    exit /b 1
)
set "MIRAI_IRODORI_PRELOAD=true"
set "MIRAI_IRODORI_HF_CHECKPOINT=dena-ai/Irodori-TTS-v4.1-Small-PDD-2step"
set "MIRAI_IRODORI_REVISION=6262e32e3ac7f4218c4b95cbaa1029eaf086afa1"
echo Starting MiRaiHead PDD 2-step server...
".venv\Scripts\python.exe" -u mirai_server.py
set "rc=%errorlevel%"
if not "%rc%"=="0" pause
exit /b %rc%
