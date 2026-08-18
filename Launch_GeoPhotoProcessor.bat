@echo off
rem ===================================================================
rem  GEO PHOTO PROCESSOR - Windows launcher
rem  (c) Nkodia Hardy | UMNG
rem
rem  Double-click this file to open the application.
rem
rem  - If a Python with Pillow is found, the app opens directly (no console).
rem  - Otherwise, the first-run setup (bootstrap.py) checks the requirements,
rem    installs what is missing FOR you, then launches the app.
rem ===================================================================
setlocal EnableDelayedExpansion
chcp 65001 >nul 2>&1

set "FOLDER=%~dp0"
set "APP=%FOLDER%GeoPhotoProcessor.pyw"
set "SETUP=%FOLDER%bootstrap.py"

if not exist "%APP%" (
    echo.
    echo  [ERROR] GeoPhotoProcessor.pyw was not found.
    echo  It must sit in the same folder as this launcher:
    echo  %FOLDER%
    echo.
    pause
    exit /b 1
)

rem --- Look at every known Python -------------------------------------
rem  READYPYW = a pythonw.exe whose Python already has Pillow + tkinter
rem  SETUPPY  = a python.exe that has tkinter (Pillow can be installed there)
set "READYPYW="
set "SETUPPY="

call :inspect "%USERPROFILE%\anaconda3\python.exe"
call :inspect "%USERPROFILE%\miniconda3\python.exe"
call :inspect "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
call :inspect "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
call :inspect "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
for /f "delims=" %%P in ('where python.exe 2^>nul') do call :inspect "%%P"

rem --- Fast path: everything is ready, open the app silently ----------
if defined READYPYW (
    start "" "%READYPYW%" "%APP%"
    exit /b 0
)

rem --- First run / missing Pillow: run the setup (visible console) ----
if defined SETUPPY (
    "%SETUPPY%" "%SETUP%"
    exit /b 0
)

echo.
echo  [ERROR] No suitable Python was found on this computer.
echo.
echo  Install Python 3 from https://python.org
echo  (tick "tcl/tk and IDLE" and "Add python.exe to PATH"),
echo  then double-click this launcher again.
echo.
pause
exit /b 1

rem --------------------------------------------------------------------
rem  :inspect <full path to python.exe>
rem  Records it as SETUPPY (tkinter present) and/or READYPYW (Pillow too).
rem --------------------------------------------------------------------
:inspect
if not exist %1 exit /b 0
%1 -c "import tkinter" >nul 2>&1
if errorlevel 1 exit /b 0
if not defined SETUPPY set "SETUPPY=%~1"
%1 -c "import PIL" >nul 2>&1
if errorlevel 1 exit /b 0
if defined READYPYW exit /b 0
if exist "%~dp1pythonw.exe" set "READYPYW=%~dp1pythonw.exe"
exit /b 0
