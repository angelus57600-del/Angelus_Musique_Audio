#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "=================================================="
echo "  ANGELUS MUSIQUE AUDIO - INSTALLATION (Mac/Linux)"
echo "=================================================="

PYTHON_CMD=""
for cmd in python3.12 python3.11 python3 python; do
    if command -v "$cmd" >/dev/null 2>&1; then
        PYTHON_CMD="$cmd"
        break
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo "[ERREUR] Python 3.11 ou 3.12 n'est pas installe."
    echo "Installez Python 3.12 via Homebrew (brew install python@3.12) ou votre gestionnaire de paquets."
    exit 1
fi

echo "[1/4] Python detecte : $PYTHON_CMD"

if [ ! -x ".venv/bin/python" ]; then
    echo "[2/4] Creation de l'environnement virtuel (.venv)..."
    "$PYTHON_CMD" -m venv .venv
else
    echo "[2/4] Environnement virtuel (.venv) deja present."
fi

echo "[3/4] Installation des dependances audio et IA..."
".venv/bin/python" -m pip install --upgrade pip --quiet
".venv/bin/python" -m pip install -r requirements.txt

chmod +x "lancer.sh" "compile.sh" 2>/dev/null || true

echo "[4/4] Creation du raccourci systeme..."
APP_DIR="$(pwd)"
OS_NAME="$(uname -s)"

if [ "$OS_NAME" = "Linux" ]; then
    DESKTOP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
    mkdir -p "$DESKTOP_DIR"
    cat > "$DESKTOP_DIR/angelus-musique-audio.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Angelus Musique Audio
Comment=Studio audio multipiste et separation IA
Exec="$APP_DIR/lancer.sh"
Icon=$APP_DIR/logo.png
Path=$APP_DIR
Terminal=false
Categories=AudioVideo;Audio;Music;
EOF
    chmod +x "$DESKTOP_DIR/angelus-musique-audio.desktop"
    if [ -d "$HOME/Desktop" ]; then
        cp "$DESKTOP_DIR/angelus-musique-audio.desktop" "$HOME/Desktop/"
        chmod +x "$HOME/Desktop/angelus-musique-audio.desktop"
    fi
    echo "Raccourci .desktop cree."
elif [ "$OS_NAME" = "Darwin" ]; then
    if [ -d "$HOME/Desktop" ]; then
        cat > "$HOME/Desktop/Angelus Musique Audio.command" <<EOF
#!/usr/bin/env bash
cd "$APP_DIR"
./lancer.sh
EOF
        chmod +x "$HOME/Desktop/Angelus Musique Audio.command"
        echo "Lanceur macOS cree sur le Bureau."
    fi
fi

echo ""
echo "=================================================="
echo "  INSTALLATION TERMINEE AVEC SUCCES !"
echo "  Lanceur : ./lancer.sh"
echo "=================================================="
