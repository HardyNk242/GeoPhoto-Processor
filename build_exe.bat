@echo off
rem ===================================================================
rem  Build GeoPhotoProcessor.exe (standalone, Python embedded)
rem  (c) Nkodia Hardy | UMNG
rem
rem  IMPORTANT: build with a python.org CPython, NOT Anaconda.
rem  Anaconda's tkinter DLLs do not bundle correctly with PyInstaller
rem  ("ImportError: DLL load failed while importing _tkinter").
rem  The 'py -3' launcher below normally points to the python.org build.
rem ===================================================================
setlocal
cd /d "%~dp0"

echo Installing build tools (Pillow, PyInstaller)...
py -3 -m pip install --upgrade Pillow pyinstaller || goto :err

echo Generating the icon...
py -3 make_icon.py || goto :err

echo Building the executable...
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "GeoPhotoProcessor" ^
  --icon app_icon.ico ^
  --paths . ^
  --hidden-import photo_terrain ^
  --exclude-module numpy --exclude-module pandas --exclude-module scipy ^
  --exclude-module matplotlib --exclude-module PyQt5 --exclude-module PySide2 ^
  --exclude-module IPython --exclude-module pytest ^
  GeoPhotoProcessor.pyw || goto :err

echo.
echo Done. The executable is here: dist\GeoPhotoProcessor.exe
pause
exit /b 0

:err
echo.
echo [ERROR] Build failed. See the messages above.
pause
exit /b 1
