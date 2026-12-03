@echo off
setlocal EnableDelayedExpansion
title Angelus Musique Audio - Lancement
color 06
echo.
echo ==================================================
echo   ANGELUS MUSIQUE AUDIO
echo   Demarrage en cours...
echo ==================================================
echo.

set "PYTHON_CMD="
set "PYTHON_LIST=%TEMP%\angelus_python_versions.txt"

rem Chercher d'abord une version Python compatible avec l'IA audio.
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

rem Repli general si aucune version ideale n'est disponible.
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
echo Veuillez installer Python depuis : https://www.python.org/downloads/
echo Cochez bien "Add Python to PATH" lors de l'installation.
echo.
pause
exit /b 1

:launch
echo Python detecte : %PYTHON_CMD%
echo.
echo Lancement d'Angelus Musique Audio...
echo.

rem Lancer le logiciel depuis le meme dossier que ce .bat.
cd /d "%~dp0"
call %PYTHON_CMD% "Angelus_Musique_Audio.py"

if !errorlevel! neq 0 (
    echo.
    echo [ERREUR] Le logiciel s'est arrete avec une erreur.
    pause
    exit /b !errorlevel!
)

endlocal
