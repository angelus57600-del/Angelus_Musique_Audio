@echo off
setlocal EnableDelayedExpansion
title Angelus Musique Audio - Installateur
color 0A
cd /d "%~dp0"

echo.
echo ==================================================
echo   ANGELUS MUSIQUE AUDIO - INSTALLATION
echo ==================================================
echo.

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
            goto :found_python
        )
        findstr /L /C:"-V:3.11" "%PYTHON_LIST%" >nul
        if !errorlevel! equ 0 (
            set "PYTHON_CMD=py -3.11"
            del "%PYTHON_LIST%" >nul 2>&1
            goto :found_python
        )
        del "%PYTHON_LIST%" >nul 2>&1
    )
)

where python >nul 2>&1
if !errorlevel! equ 0 (
    set "PYTHON_CMD=python"
    goto :found_python
)

where python3 >nul 2>&1
if !errorlevel! equ 0 (
    set "PYTHON_CMD=python3"
    goto :found_python
)

echo [ERREUR] Python 3.11 ou 3.12 n'est pas installe sur cet ordinateur.
echo.
echo Telechargez Python 3.12 ici : https://www.python.org/downloads/
echo IMPORTANT : Cochez "Add Python to PATH" lors de l'installation.
echo.
pause
exit /b 1

:found_python
echo [1/4] Python detecte : %PYTHON_CMD%

if not exist ".venv\Scripts\python.exe" (
    echo [2/4] Creation de l'environnement virtuel (.venv)...
    call %PYTHON_CMD% -m venv .venv
    if !errorlevel! neq 0 (
        echo [ERREUR] Impossible de creer l'environnement virtuel.
        pause
        exit /b 1
    )
) else (
    echo [2/4] Environnement virtuel (.venv) deja present.
)

echo [3/4] Installation des dependances audio et IA (patientez)...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if !errorlevel! neq 0 (
    echo [ERREUR] Echec de l'installation des dependances.
    pause
    exit /b 1
)

echo [4/4] Creation des raccourcis (Bureau et Menu Demarrer)...
set "APP_DIR=%~dp0"
if "%APP_DIR:~-1%"=="\" set "APP_DIR=%APP_DIR:~0,-1%"
set "TARGET_PATH=%APP_DIR%\Lancer_Angelus_Audio.bat"
if exist "%APP_DIR%\dist\Angelus_Musique_Audio\Angelus_Musique_Audio.exe" (
    set "TARGET_PATH=%APP_DIR%\dist\Angelus_Musique_Audio\Angelus_Musique_Audio.exe"
)
set "ICON_PATH=%APP_DIR%\logo.ico"

powershell -NoProfile -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; foreach ($dir in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) { $lnk = $ws.CreateShortcut((Join-Path $dir 'Angelus Musique Audio.lnk')); $lnk.TargetPath = '%TARGET_PATH%'; $lnk.WorkingDirectory = '%APP_DIR%'; if (Test-Path '%ICON_PATH%') { $lnk.IconLocation = '%ICON_PATH%' }; $lnk.Description = 'Angelus Musique Audio - Studio Multipiste'; $lnk.Save() }"

echo.
echo ==================================================
echo   INSTALLATION TERMINEE AVEC SUCCES !
echo   - Raccourci cree sur le Bureau
echo   - Raccourci cree dans le Menu Demarrer
echo   - Lanceur : Lancer_Angelus_Audio.bat
echo ==================================================
echo.
choice /C ON /M "Voulez-vous lancer Angelus Musique Audio maintenant ? (O/N)"
if !errorlevel! equ 1 (
    call "%~dp0Lancer_Angelus_Audio.bat"
)
endlocal
