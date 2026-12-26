@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .buildenv || exit /b 1
.buildenv\Scripts\python.exe -m pip install -r requirements.txt "pyinstaller>=6.15,<7" || exit /b 1
.buildenv\Scripts\python.exe test_mfa.py || exit /b 1
.buildenv\Scripts\python.exe test_resize.py || exit /b 1
.buildenv\Scripts\python.exe test_terminal.py || exit /b 1
.buildenv\Scripts\python.exe test_tips.py || exit /b 1
.buildenv\Scripts\python.exe test_operations.py || exit /b 1
.buildenv\Scripts\python.exe test_blocks.py || exit /b 1
.buildenv\Scripts\python.exe test_app.py || exit /b 1
.buildenv\Scripts\python.exe -m PyInstaller --clean --noconfirm --windowed --onedir --icon Handlanger.ico --add-data "Handlanger.ico:." --collect-all bcrypt --collect-submodules asyncssh --name Handlanger --hidden-import PySide6.QtCore --hidden-import PySide6.QtGui --hidden-import PySide6.QtWidgets handlanger.py || exit /b 1
.buildenv\Scripts\python.exe test_packaged.py || exit /b 1
