@echo off
setlocal
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"
set "PYTHONUNBUFFERED=1"
set "SPEECH_ROOT=%~dp0."
if not defined SPEECHBRIDGE_WHISPER_ENV set "SPEECHBRIDGE_WHISPER_ENV=%SPEECH_ROOT%\whisper-env"
set "PYTHON_EXE=%SPEECHBRIDGE_WHISPER_ENV%\Scripts\python.exe"
set "GUI_SCRIPT=%SPEECH_ROOT%\scripts\speech_gui.py"

if not exist "%PYTHON_EXE%" (
    echo ERROR: Python not found: "%PYTHON_EXE%"
    pause
    exit /b 1
)
if not exist "%GUI_SCRIPT%" (
    echo ERROR: GUI script not found: "%GUI_SCRIPT%"
    pause
    exit /b 1
)

cd /d "%SPEECH_ROOT%"
"%PYTHON_EXE%" "%GUI_SCRIPT%"
if errorlevel 1 (
    echo.
    echo Speech GUI stopped with an error.
    pause
    exit /b 1
)
endlocal
