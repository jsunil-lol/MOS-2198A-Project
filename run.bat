@echo off
REM One-command launcher for Supplier Rescue AI on Windows.
REM Double-click this file, or run "run.bat" in Command Prompt from this folder.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment...
  py -3 -m venv .venv 2>nul || python -m venv .venv
  if not exist ".venv\Scripts\python.exe" (
    echo.
    echo Could not find Python. Install Python 3 from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" during setup, then run this file again.
    pause
    exit /b 1
  )
)

echo Installing packages (first run takes a minute)...
".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt
if errorlevel 1 (
  echo.
  echo Package install failed. Check your internet connection and run this file again.
  pause
  exit /b 1
)

if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo Created .env. An API key is optional: the sample scenario runs without one.
)

echo Starting the app at http://localhost:8501  (close this window to stop it)
".venv\Scripts\python.exe" -m streamlit run app.py
pause
