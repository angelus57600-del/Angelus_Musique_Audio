#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=================================================="
echo "  ANGELUS MUSIQUE AUDIO"
echo "  Demarrage en cours..."
echo "=================================================="

if [ -x "dist/Angelus_Musique_Audio/Angelus_Musique_Audio" ]; then
    exec "./dist/Angelus_Musique_Audio/Angelus_Musique_Audio"
elif [ -d "dist/Angelus_Musique_Audio.app" ] && command -v open >/dev/null 2>&1; then
    open "dist/Angelus_Musique_Audio.app"
    exit 0
fi

if [ -x ".venv/bin/python" ]; then
    exec ".venv/bin/python" "Angelus_Musique_Audio.py"
fi

for cmd in python3.12 python3.11 python3 python; do
    if command -v "$cmd" >/dev/null 2>&1; then
        exec "$cmd" "Angelus_Musique_Audio.py"
    fi
done

echo "[ERREUR] Python 3.11/3.12 introuvable. Lancez d'abord ./installer.sh"
exit 1
