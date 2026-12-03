#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "Compilation de Angelus Musique Audio ($(uname -s))..."
PYTHON_BIN=".venv/bin/python"
if [ ! -x "$PYTHON_BIN" ]; then
    PYTHON_BIN="$(command -v python3 || command -v python)"
fi

"$PYTHON_BIN" -m PyInstaller --noconfirm --clean --windowed --onedir \
  --icon="logo.png" \
  --name "Angelus_Musique_Audio" \
  --add-data "logo.png:." \
  --add-data "studio_ai:studio_ai" \
  --hidden-import soundfile \
  --hidden-import sounddevice \
  --hidden-import imageio_ffmpeg \
  Angelus_Musique_Audio.py

echo "Compilation terminee dans dist/"
