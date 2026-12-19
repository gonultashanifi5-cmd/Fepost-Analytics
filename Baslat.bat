@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if not exist ".venv\Scripts\python.exe" py -3.13 -m venv .venv
    if not exist ".venv\Scripts\python.exe" py -3.14 -m venv .venv
    if not exist ".venv\Scripts\python.exe" if exist "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" -m venv .venv
    if not exist ".venv\Scripts\python.exe" python -m venv .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo Python 3.12, 3.13 veya 3.14 kurup tekrar deneyin.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,pandas,numpy,sklearn,PySide6" >nul 2>&1
if errorlevel 1 (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Bagimlilik kurulumu basarisiz.
        pause
        exit /b 1
    )
)
".venv\Scripts\python.exe" run.py
pause
