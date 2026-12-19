@echo off
cd /d "%~dp0"
python png2ico_gui.py
if errorlevel 1 pause