@echo off
:: RedeCanais CLI - Launcher Windows (10/11)
setlocal
set SCRIPT_DIR=%~dp0
set VENV_DIR=%SCRIPT_DIR%venv

if exist "%VENV_DIR%\Scripts\activate.bat" (
    call "%VENV_DIR%\Scripts\activate.bat"
    python "%SCRIPT_DIR%redecanais_cli.py" %*
) else (
    echo Ambiente virtual nao encontrado.
    echo Execute primeiro: py install.py
    pause
)
