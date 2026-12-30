#!/usr/bin/env bash
# Vérifie la version fabriquée par package_unix.sh : fonction principale, puis démarrage.
set -euo pipefail
cd "$(dirname "$0")/.."
export HOME="$PWD/_work/home"
unset XDG_DATA_HOME XDG_CACHE_HOME || true
mkdir -p "$HOME"
if [ "$(uname -s)" = "Darwin" ]; then
  ROOT="$PWD/_work/Angelus Musique Audio.app/Contents/Resources"
  RUN=("$PWD/_work/Angelus Musique Audio.app/Contents/MacOS/Angelus_Musique_Audio")
else
  ROOT="$PWD/_work/Angelus_Musique_Audio"
  RUN=(xvfb-run -a "$ROOT/Angelus_Musique_Audio")
fi
export PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 ANGELUS_AUDIO_PACKAGED=1

echo "== Fonction principale"
(cd "$ROOT/app" && "$ROOT/python/bin/python3" - <<'EOF'
import os, sys
sys.path.insert(0, os.getcwd())
import numpy as np, soundfile as sf, sounddevice, imageio_ffmpeg
from studio_ai import SeparationPipeline, StemCache
imageio_ffmpeg.get_ffmpeg_exe()
sr = 44100
t = np.arange(sr * 8) / sr
tone = 0.2 * np.sin(2 * np.pi * 220 * t) + 0.1 * np.sin(2 * np.pi * 440 * t) * (np.sin(2 * np.pi * 2 * t) > 0)
wav = os.path.join(os.environ["HOME"], "essai.wav")
sf.write(wav, np.stack([tone, tone], 1).astype("float32"), sr)
os.chdir(os.environ["HOME"])
result = SeparationPipeline(StemCache()).analyze_file(wav)
print([(s.name) for s in result.stems])
assert result.stems, "aucune piste separee"
EOF
)

echo "== Démarrage"
"${RUN[@]}" > _work/run.log 2>&1 & pid=$!
sleep 45
alive=0; kill -0 "$pid" 2>/dev/null && alive=1
cat _work/run.log
kill "$pid" 2>/dev/null || true
pkill -f "$ROOT/python/bin/python3" 2>/dev/null || true
test "$alive" -eq 1
if grep -q "Traceback" _work/run.log; then echo "Erreur Python au démarrage"; exit 1; fi
if find "$HOME" -name crash_log.txt | grep -q .; then find "$HOME" -name crash_log.txt -exec cat {} \;; exit 1; fi
if [ "$(uname -s)" = "Darwin" ]; then codesign --verify --strict "_work/Angelus Musique Audio.app"; fi
echo "OK"
