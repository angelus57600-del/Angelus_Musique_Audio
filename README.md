<p align="center">
  <img src="logo.png" alt="Angelus Musique Audio Logo" width="140" />
</p>

<h1 align="center">Angelus Musique Audio</h1>

<p align="center">
  <strong>Studio audio multipiste &amp; séparation IA (PySide6 · Demucs · SoundDevice)</strong>
</p>

<p align="center">
  <a href="https://github.com/angelus57600-del/Angelus_Musique_Audio/releases/latest">
    <strong>Télécharger la dernière version (Release v6.0)</strong>
  </a>
</p>

---

## Présentation

**Angelus Musique Audio** est un studio audio multipiste multiplateforme (**Windows, macOS, Linux**) conçu avec **PySide6**.  
Il permet de charger plusieurs pistes (ou un mix unique), de visualiser les formes d'onde, de couper/isoler des pistes en direct, d'enregistrer au micro, de transformer la voix et de séparer automatiquement la musique et les voix grâce à l'IA (`htdemucs` + découpage vocal par phrases `voice-split-v4`).

---

## Aperçu de l'interface

### Écran de démarrage & logo animé
<p align="center">
  <img src="docs/screenshots/splash.png" alt="Écran de démarrage animé" width="460" />
</p>

### Studio multipiste & modificateur de voix
<p align="center">
  <img src="docs/screenshots/studio_voice.png" alt="Studio multipiste et modificateur de voix" width="880" />
</p>

### Séparation IA (Stems Musique & Voix)
<p align="center">
  <img src="docs/screenshots/studio_ai.png" alt="Analyse IA des stems" width="880" />
</p>

---

## Fonctionnalités principales

- **Studio Multipiste visuel** :
  - Chargement par glisser-déposer ou via le sélecteur (`MP3`, `WAV`, `FLAC`, `M4A`, `OGG`, `AAC` avec repli automatique `ffmpeg`).
  - Boutons rapides par piste : **Muet**, **Edit**, **Solo**, **Nom**, **Exp** (export WAV), **X**.
  - Sélection visuelle à la souris sur la forme d'onde, lecture directe du mix, de la piste active ou de la sélection.
- **Séparation IA (`htdemucs` + `voice-split-v4`)** :
  - Sépare proprement la **piste musique** (sans écraser les médiums) et les **pistes voix**.
  - Découpage vocal par **phrases continues** avec fondu enchaîné doux (`45 ms`) pour éviter toute voix hachée.
  - Accélération GPU automatique (`CUDA` si disponible) et rééchantillonnage haute qualité (`torchaudio` / `scipy`).
- **Modificateur de voix** :
  - Presets intégrés (*Naturel*, *Narrateur*, *Guerrier*, *Vieil homme*, *Jeune héroïne*, *Esprit*, *Créature*, *Robot*) et réglages fins (*Pitch*, *Presence*, *Warmth*, *Reverb*).
- **Enregistrement micro** :
  - Sélection du périphérique d'entrée, vumètre en direct, fenêtre de texte/prompteur et ajout direct comme piste du studio.
- **Segments & Mix direct** :
  - Création de segments depuis la sélection et export groupé en WAV, plus export de manifeste runtime JSON (`angelus.audio.runtime.v1`).

---

## Raccourcis clavier

| Raccourci | Action |
| :--- | :--- |
| `Ctrl + O` | Ajouter des pistes audio |
| `Espace` | Lecture / Stop du mix |
| `Échap` | Effacer la sélection active |

---

## Installation & Lancement (Windows, macOS, Linux)

### Windows
1. Double-cliquez sur **`Installer_Angelus_Audio.bat`** (crée `.venv`, installe les dépendances et ajoute les raccourcis Bureau / Menu Démarrer).
2. Lancez via **`Lancer_Angelus_Audio.bat`** ou le raccourci du Bureau.

### macOS & Linux — version prête à lancer
- **Linux (x64)** : `Angelus_Musique_Audio-Linux-x86_64.tar.gz` ([Releases](https://github.com/angelus57600-del/Angelus_Musique_Audio/releases/latest)). Extraire puis lancer `./Angelus_Musique_Audio/Angelus_Musique_Audio`. Sous Debian/Ubuntu, installer d'abord : `sudo apt install libportaudio2 libxcb-cursor0`. La séparation IA y utilise le processeur.
- **macOS** : `Angelus_Musique_Audio-macOS-AppleSilicon.zip` (puces M1 et suivantes) ou `Angelus_Musique_Audio-macOS-Intel.zip`. Extraire puis ouvrir l'application. Elle n'est pas signée par Apple : au premier lancement, autorisez-la dans *Réglages Système > Confidentialité et sécurité*.

### macOS & Linux — depuis les sources (carte NVIDIA possible sous Linux)
```bash
chmod +x installer.sh lancer.sh compile.sh
./installer.sh
./lancer.sh
```
L'installateur crée un environnement virtuel (`.venv`), installe les dépendances et ajoute un raccourci sur le Bureau (`Angelus Musique Audio.command` sur macOS, `.desktop` sur Linux).  
*(Sous Linux Debian/Ubuntu, si `sounddevice` a besoin de PortAudio : `sudo apt install libportaudio2`.)*

### Compilation en exécutable autonome
- **Windows** : `compile.bat` → génère `dist\Angelus_Musique_Audio\Angelus_Musique_Audio.exe`
- **macOS / Linux** : `./compile.sh` → génère `dist/Angelus_Musique_Audio.app` (macOS) ou `dist/Angelus_Musique_Audio/Angelus_Musique_Audio` (Linux)

---

## Structure du projet

```text
Angelus_Musique_Audio/
├── Angelus_Musique_Audio.py     # Application principale PySide6
├── Lancer_Angelus_Audio.bat     # Lanceur Windows
├── compile.bat                  # Script de compilation PyInstaller
├── requirements.txt             # Dépendances Python
├── logo.png / logo.ico          # Logo vectoriel haute résolution
├── docs/screenshots/            # Captures d'écran de l'interface
└── studio_ai/                   # Moteur audio, IA & widgets
    ├── audio_utils.py           # Limiteur transparent, normalisation, F0
    ├── logo_widget.py           # Logo vectoriel animé & écran de chargement
    ├── separation_pipeline.py   # Pipeline Demucs + voice-split-v4
    ├── ui_widgets.py            # Pistes (TrackLane) & segments (SegmentRow)
    ├── voice_fx.py              # Traitement et presets vocaux
    ├── playback.py              # Lecture SoundDevice
    ├── recording.py             # Capture micro
    ├── export_utils.py          # Export WAV & dossiers
    └── ...
```
