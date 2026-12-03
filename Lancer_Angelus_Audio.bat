@echo off
setlocal EnableDelayedExpansion
title Angelus Musique Audio - Lancement
color 0B
cd /d "%~dp0"

echo.
echo ==================================================
echo   ANGELUS MUSIQUE AUDIO
echo   Demarrage en cours...
echo ==================================================
echo.

if exist "dist\Angelus_Musique_Audio\Angelus_Musique_Audio.exe" (
    echo Lancement de l'executable compile...
    start "" "%~dp0dist\Angelus_Musique_Audio\Angelus_Musique_Audio.exe"
    exit /b 0
)

if exist ".venv\Scripts\pythonw.exe" (
    echo Lancement via l'environnement virtuel (.venv)...
    start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0Angelus_Musique_Audio.py"
    exit /b 0
)

if exist ".venv\Scripts\python.exe" (
    echo Lancement via l'environnement virtuel (.venv)...
    ".venv\Scripts\python.exe" "Angelus_Musique_Audio.py"
    if !errorlevel! neq 0 (
        echo [ERREUR] Le logiciel s'est arrete avec une erreur.
        pause
        exit /b !errorlevel!
    )
    exit /b 0
)

set "PYTHON_CMD="
set "PYTHON_LIST=%TEMP%\angelus_python_versions.txt"

where py >nul 2>&1
if !errorlevel! equ 0 (
    py -0p 1>"%PYTHON_LIST%" 2>nul
    if exist "%PYTHON_LIST%" (
        findstr /L /C:"-V:3.12" "%PYTHON_LIST%" >nul
        if !errorlevel! equ 0 (
            set "PYTHON_CMD=py -3.12"
            del "%PYTHON_LIST%" >nul 2>&1
            goto :launch
        )
        findstr /L /C:"-V:3.11" "%PYTHON_LIST%" >nul
        if !errorlevel! equ 0 (
            set "PYTHON_CMD=py -3.11"
            del "%PYTHON_LIST%" >nul 2>&1
            goto :launch
        )
        del "%PYTHON_LIST%" >nul 2>&1
    )
)

where python >nul 2>&1
if !errorlevel! equ 0 (
    set "PYTHON_CMD=python"
    goto :launch
)

where python3 >nul 2>&1
if !errorlevel! equ 0 (
    set "PYTHON_CMD=python3"
    goto :launch
)

echo [ERREUR] Python n'est pas installe sur cet ordinateur.
echo.
echo Lancez d'abord Installer_Angelus_Audio.bat ou installez Python 3.12 depuis :
echo https://www.python.org/downloads/
echo.
pause
exit /b 1

:launch
echo Python detecte : %PYTHON_CMD%
call %PYTHON_CMD% "Angelus_Musique_Audio.py"
if !errorlevel! neq 0 (
    echo.
    echo [ERREUR] Le logiciel s'est arrete avec une erreur.
    pause
    exit /b !errorlevel!
)
endlocal
