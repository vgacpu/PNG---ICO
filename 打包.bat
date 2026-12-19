@echo off
cd /d "%~dp0"
title Nuitka Builder - PNG2ICO

echo ========================================================
echo   PNG2ICO Nuitka Build Script (ASCII Temp Path)
echo ========================================================
echo.

set "PYTHON_EXE=python"
if exist "G:\AI-env\python.exe" (
    where python >nul 2>&1
    if errorlevel 1 set "PYTHON_EXE=G:\AI-env\python.exe"
)

set "ENTRY_SCRIPT=png2ico_gui.py"
set "APP_NAME=PNG2ICO.exe"
set "ICON_FILE=logo.ico"
set "TEMP_BUILD_DIR=C:\nuitka_build_png2ico"
set "FINAL_OUT_DIR=%~dp0build"

if not exist "%ENTRY_SCRIPT%" (
    echo [ERROR] Cannot find %ENTRY_SCRIPT%
    pause
    exit /b 1
)

echo [1/4] Preparing clean ASCII directory: %TEMP_BUILD_DIR%
if exist "%TEMP_BUILD_DIR%" rmdir /s /q "%TEMP_BUILD_DIR%" 2>nul
mkdir "%TEMP_BUILD_DIR%"
copy /y "%ENTRY_SCRIPT%" "%TEMP_BUILD_DIR%\" >nul

set "ICON_ARG="
if exist "%ICON_FILE%" (
    echo [INFO] Embedding icon: %ICON_FILE%
    copy /y "%ICON_FILE%" "%TEMP_BUILD_DIR%\" >nul
    set "ICON_ARG=--windows-icon-from-ico=%ICON_FILE%"
)

echo.
echo [2/4] Compiling with Nuitka in %TEMP_BUILD_DIR%...
pushd "%TEMP_BUILD_DIR%"
call "%PYTHON_EXE%" -m nuitka --onefile --windows-console-mode=disable --enable-plugin=tk-inter --nofollow-import-to=numpy,scipy,matplotlib,torch,torchvision,torchaudio,cv2,PySide6,PyQt6,PyQt5,IPython,pytest --output-dir=out --output-filename="%APP_NAME%" %ICON_ARG% "%ENTRY_SCRIPT%"
set "BUILD_ERR=%errorlevel%"
popd

if not "%BUILD_ERR%"=="0" (
    echo.
    echo [ERROR] Nuitka build failed!
    pause
    exit /b 1
)

echo.
echo [3/4] Copying executable to build folder and cleaning temp...
if not exist "%FINAL_OUT_DIR%" mkdir "%FINAL_OUT_DIR%"
copy /y "%TEMP_BUILD_DIR%\out\%APP_NAME%" "%FINAL_OUT_DIR%\%APP_NAME%" >nul
rmdir /s /q "%TEMP_BUILD_DIR%" 2>nul

echo.
echo [4/4] Done! Output: "%FINAL_OUT_DIR%\%APP_NAME%"
explorer /select,"%FINAL_OUT_DIR%\%APP_NAME%"
pause