@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Build ProxyQualityCheck.exe (PySide6 Fluent) ===
python -m pip install -q pyinstaller -r requirements.txt
echo Dang build (mat vai phut, PySide6 lon)...
python -m PyInstaller --noconfirm --onefile --windowed --name ProxyQualityCheck --icon "img\app.ico" --add-data "img\app.ico;img" --collect-all qfluentwidgets --exclude-module PyQt5 --exclude-module PyQt6 --exclude-module PySide2 --exclude-module IPython --exclude-module zmq --exclude-module pandas --exclude-module notebook --exclude-module jedi --exclude-module scipy gui.py
echo.
if exist "dist\ProxyQualityCheck.exe" (
    echo [XONG] File o: dist\ProxyQualityCheck.exe
) else (
    echo [LOI] Build that bai, xem log o tren.
)
pause
