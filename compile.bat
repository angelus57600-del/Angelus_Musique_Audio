@echo off
setlocal
cd /d "%~dp0"
echo Compilation de Angelus Musique Audio...
pyinstaller --noconfirm --clean --windowed --onedir ^
  --icon=logo.ico ^
  --name "Angelus_Musique_Audio" ^
  --add-data "logo.png;." ^
  --add-data "studio_ai;studio_ai" ^
  --hidden-import soundfile ^
  --hidden-import sounddevice ^
  --hidden-import imageio_ffmpeg ^
  Angelus_Musique_Audio.py
if errorlevel 1 (
    echo [ERREUR] Echec de la compilation.
    exit /b 1
)
echo Compilation terminee : dist\Angelus_Musique_Audio\Angelus_Musique_Audio.exe
endlocal
