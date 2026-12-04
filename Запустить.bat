@echo off
chcp 65001 >nul
cd /d "%~dp0"

call start-mysql.bat

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main.py
) else (
    py main.py
)

if errorlevel 1 pause
