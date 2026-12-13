@echo off
rem Printer Bridge - inicio manual (duplo clique ou atalho)
setlocal

cd /d "%~dp0.."

if not exist "logs" mkdir "logs"
if not exist ".venv\Scripts\python.exe" (
    echo Ambiente virtual nao encontrado. Rode antes:
    echo   powershell -ExecutionPolicy Bypass -File scripts\install.ps1
    pause
    exit /b 1
)

".venv\Scripts\python.exe" run.py
pause
