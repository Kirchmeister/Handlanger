@echo off
setlocal
cd /d "%~dp0"
if exist "Handlanger.exe" (
  start "" "Handlanger.exe"
  exit /b
)
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || goto error
)
fc /b requirements.txt .venv\installed.txt >nul 2>&1
if errorlevel 1 (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto error
  copy /y requirements.txt .venv\installed.txt >nul
)
.venv\Scripts\python.exe handlanger.py
if not errorlevel 1 exit /b 0
:error
echo Please install Python 3.12 x64 with the Windows launcher and check the messages above.
pause
exit /b 1
