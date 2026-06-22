@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Proxy Quality Check ===
python --version >nul 2>&1
if errorlevel 1 (
    echo [LOI] Chua cai Python. Tai tai: https://www.python.org/downloads/
    echo Nho tick "Add Python to PATH" khi cai.
    pause
    exit /b 1
)
echo Dang kiem tra/cai thu vien can thiet...
python -m pip install -q -r requirements.txt
echo Dang mo giao dien...
python gui.py
if errorlevel 1 pause
