#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Angelus Musique Audio v6.0 — PySide6
Studio audio multipiste avec chargement de pistes, selection visuelle,
mix direct par mute/lecture/export et enregistrement micro.
"""

import os
import platform
import subprocess
import sys
import threading
import time
import importlib.util
from pathlib import Path


# ── Auto-installation de PySide6 au premier lancement ─────────────────────────
try:
    import PySide6  # noqa: F401
except ImportError:
    import subprocess as _sp
    import sys as _sys
    _sp.run([_sys.executable, "-m", "pip", "install", "PySide6", "--quiet"], check=False)

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QIcon, QKeySequence, QPainter, QPen, QPixmap, QPolygon, QShortcut
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from studio_ai import (
    AngelusLogoWidget,
    AngelusSplashScreen,
    SegmentRow,
    SeparationPipeline,
    StemCache,
    StudioSessionState,
    TrackLane,
    build_recording_callback,
    build_debug_text,
    build_preview_peaks,
    build_segment_entry,
    build_track_entry,
    build_runtime_manifest,
    detect_voice_gender,
    ensure_logo_file,
    export_audio_file,
    export_segments_to_dir,
    get_active_track,
    get_max_duration,
    lane_usable_width,
    list_input_devices,
    open_folder,
    peak_normalize,
    play_block,
    process_voice_audio,
    prepare_mix_output,
    remove_track_state,
    render_logo_pixmap,
    resample_preview,
    sample_to_x,
    selection_label,
    segment_summary_label,
    stop_playback,
    suppress_voice_residuals,
    track_summary_label,
    write_runtime_manifest,
    x_to_sample,
)
from studio_ai.transport import PlaybackVisualState


ROOT = Path(__file__).resolve().parent
if os.environ.get("ANGELUS_AUDIO_PACKAGED"):
    # Paquets Linux/macOS : ne rien ecrire dans l'application elle-meme.
    LOG_DIR = Path.home() / ".angelus_studio_cache"
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    os.chdir(LOG_DIR)
else:
    LOG_DIR = ROOT
DIAG_LOG_PATH = LOG_DIR / "angelus_audio_diagnostic.log"

# ── Palette moderne sobre ──────────────────────────────────────────────────────
BG_ROOT = "#101317"
BG_PANEL = "#14181f"
BG_CARD = "#171b21"
BG_CARD_ALT = "#1e232b"
BG_ACCENT = "#0d1117"
TEXT = "#e7eaf0"
TEXT_DIM = "#a0a7b4"
TEXT_SOFT = "#646c7a"
LINE = "#262c36"
GOLD = "#7aa2f7"        # accent principal
GOLD_DEEP = "#3d5a94"
TEAL = "#56a08e"
BLUE = "#7aa2f7"
GREEN = "#63b995"
RED = "#e06c75"
ORANGE = "#e5a15d"
BTN_GRAY = "#262c36"
PINK = "#b48ead"

LANE_CTRL_WIDTH = 290
LANE_HEIGHT = 72

GLOBAL_QSS = f"""
QMainWindow, QDialog {{ background: {BG_ROOT}; }}
QWidget {{ color: {TEXT}; font-family: 'Segoe UI', -apple-system, 'Helvetica Neue', Arial, sans-serif; font-size: 13px; }}
QLabel {{ background: transparent; }}
QPushButton {{
    background: {BG_CARD_ALT};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 600;
}}
QPushButton:hover {{ background: {LINE}; border-color: #3a4150; }}
QPushButton:pressed {{ background: {BG_CARD}; }}
QPushButton:disabled {{ background: {BG_CARD}; color: #4a5160; border-color: {LINE}; }}
QPushButton#primary {{
    background: {GOLD};
    color: #0d1117;
    border: none;
}}
QPushButton#primary:hover {{ background: #8fb3f9; }}
QPushButton#primary:disabled {{ background: {BG_CARD_ALT}; color: #4a5160; }}
QLineEdit {{
    background: {BG_CARD_ALT};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 6px 10px;
}}
QLineEdit:focus {{ border-color: {GOLD}; }}
QLineEdit:read-only {{ color: {TEXT_DIM}; }}
QTextEdit {{
    background: {BG_CARD_ALT};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 6px;
}}
QComboBox {{
    background: {BG_CARD_ALT};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 5px 10px;
}}
QComboBox:hover {{ border-color: {GOLD}; }}
QComboBox QAbstractItemView {{
    background: {BG_CARD_ALT};
    color: {TEXT};
    border: 1px solid {LINE};
    selection-background-color: #1c2533;
    selection-color: {GOLD};
    outline: none;
}}
QProgressBar {{
    background: {BG_CARD_ALT};
    border: none;
    border-radius: 5px;
    min-height: 10px;
    max-height: 10px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{ background: {GOLD}; border-radius: 5px; }}
QSlider::groove:horizontal {{ height: 5px; background: {LINE}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    background: {GOLD}; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px;
}}
QSlider::sub-page:horizontal {{ background: {GOLD}; border-radius: 2px; }}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #3a4150; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QMessageBox {{ background: {BG_CARD}; }}
QCheckBox {{ color: {TEXT_DIM}; }}
QCheckBox::indicator {{ width: 15px; height: 15px; border-radius: 4px;
    border: 2px solid #3a4150; background: {BG_CARD_ALT}; }}
QCheckBox::indicator:checked {{ background: {GOLD}; border: 2px solid {GOLD}; }}
QTabWidget::pane {{
    background: {BG_PANEL};
    border: 1px solid {LINE};
    border-radius: 10px;
    top: -1px;
}}
QTabBar::tab {{
    background: {BG_CARD};
    color: {TEXT_DIM};
    border: 1px solid {LINE};
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 7px 14px;
    margin-right: 4px;
    font-size: 12px;
    font-weight: 600;
}}
QTabBar::tab:selected {{
    background: {BG_PANEL};
    color: {GOLD};
    border-color: {LINE};
}}
QTabBar::tab:hover:!selected {{
    background: {BG_CARD_ALT};
    color: {TEXT};
}}
"""


# ── Compatibilite : variables observables (equivalent StringVar/DoubleVar) ────
class _Var:
    def __init__(self, value=None):
        self._value = value
        self._subs = []

    def get(self):
        return self._value

    def set(self, value):
        self._value = value
        for fn in list(self._subs):
            try:
                fn(value)
            except RuntimeError:
                pass

    def subscribe(self, fn):
        self._subs.append(fn)
        fn(self._value)


class StringVar(_Var):
    def __init__(self, value=""):
        super().__init__(value)


class DoubleVar(_Var):
    def __init__(self, value=0.0):
        super().__init__(float(value))

    def set(self, value):
        super().set(float(value))


# ── Compatibilite : dispatcher thread-safe (equivalent root.after) ────────────
class RootShim(QObject):
    _invoke = Signal(object)

    def __init__(self, window):
        super().__init__()
        self.window = window
        self._invoke.connect(self._run, Qt.QueuedConnection)

    @staticmethod
    def _run(fn):
        fn()

    def after(self, ms, fn):
        if ms <= 0:
            self._invoke.emit(fn)
            return None
        timer = QTimer(self.window)
        timer.setSingleShot(True)
        timer.timeout.connect(fn)
        timer.start(int(ms))
        return timer

    def after_cancel(self, timer):
        if timer is not None:
            try:
                timer.stop()
            except Exception:
                pass

    def update_idletasks(self):
        QApplication.processEvents()

    def destroy(self):
        self.window.close()


# ── Compatibilite : boites de dialogue ─────────────────────────────────────────
def _filetypes_to_filter(filetypes):
    parts = []
    for label, patterns in filetypes or []:
        parts.append(f"{label} ({patterns})")
    return ";;".join(parts) if parts else "Tous les fichiers (*.*)"


class messagebox:
    parent = None

    @classmethod
    def showinfo(cls, title, message, **_k):
        QMessageBox.information(cls.parent, title, message)

    @classmethod
    def showwarning(cls, title, message, **_k):
        QMessageBox.warning(cls.parent, title, message)

    @classmethod
    def showerror(cls, title, message, **_k):
        QMessageBox.critical(cls.parent, title, message)

    @classmethod
    def askyesno(cls, title, message, **_k):
        res = QMessageBox.question(
            cls.parent, title, message,
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes,
        )
        return res == QMessageBox.Yes


class filedialog:
    parent = None

    @classmethod
    def askopenfilenames(cls, title="", filetypes=None, **_k):
        paths, _f = QFileDialog.getOpenFileNames(
            cls.parent, title, "", _filetypes_to_filter(filetypes))
        return tuple(paths)

    @classmethod
    def askopenfilename(cls, title="", filetypes=None, parent=None, **_k):
        path, _f = QFileDialog.getOpenFileName(
            parent or cls.parent, title, "", _filetypes_to_filter(filetypes))
        return path

    @classmethod
    def asksaveasfilename(cls, title="", defaultextension="", initialfile="", filetypes=None, **_k):
        path, _f = QFileDialog.getSaveFileName(
            cls.parent, title, initialfile, _filetypes_to_filter(filetypes))
        if path and defaultextension and not os.path.splitext(path)[1]:
            path += defaultextension
        return path

    @classmethod
    def askdirectory(cls, title="", **_k):
        return QFileDialog.getExistingDirectory(cls.parent, title)


class simpledialog:
    @staticmethod
    def askstring(title, prompt, initialvalue="", parent=None):
        text, ok = QInputDialog.getText(parent, title, prompt, QLineEdit.Normal, initialvalue)
        return text if ok else None


# ── Widgets utilitaires ────────────────────────────────────────────────────────
class RulerWidget(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setFixedHeight(28)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def paintEvent(self, _event):
        app = self.app
        width = self.width()
        height = self.height()
        p = QPainter(self)
        p.fillRect(0, 0, width, height, QColor(BG_ACCENT))
        max_duration = app._get_max_duration()
        if width < 8 or max_duration <= 0:
            p.end()
            return
        marks = 12
        p.setPen(QPen(QColor(LINE), 1))
        font = p.font()
        font.setFamily("Consolas")
        font.setPointSize(7)
        p.setFont(font)
        for i in range(marks + 1):
            x = int((width - 1) * i / marks)
            label = app._fmt_time(max_duration * i / marks)
            p.setPen(QPen(QColor(LINE), 1))
            p.drawLine(x, 0, x, height)
            p.setPen(QPen(QColor(TEXT_SOFT)))
            p.drawText(x + 3, 10, label)
        playhead_sec = app._current_playhead_sec()
        if playhead_sec is not None:
            x = int((width - 1) * min(playhead_sec / max_duration, 1.0))
            p.setPen(QPen(QColor(RED), 2))
            p.drawLine(x, 0, x, height)
            p.setBrush(QColor(RED))
            p.drawPolygon(QPolygon([QPoint(x - 5, 0), QPoint(x + 5, 0), QPoint(x, 7)]))
        p.end()


class FloatSlider(QFrame):
    """Slider flottant avec titre et valeur, lie a une DoubleVar."""

    def __init__(self, label, variable, from_, to_, resolution=0.05):
        super().__init__()
        self.setStyleSheet(
            f"QFrame {{ background:{BG_CARD_ALT}; border-radius:8px; }}")
        self.var = variable
        self._res = resolution
        self._from = from_
        self._steps = int(round((to_ - from_) / resolution))
        self._updating = False

        v = QVBoxLayout(self)
        v.setContentsMargins(10, 8, 10, 8)
        v.setSpacing(2)
        top = QHBoxLayout()
        t_lbl = QLabel(label)
        t_lbl.setStyleSheet(f"color:{TEXT_SOFT}; font-size:10px; font-weight:700; background:transparent;")
        self._val_lbl = QLabel("")
        self._val_lbl.setStyleSheet(f"color:{TEXT_DIM}; font-size:10px; background:transparent;")
        top.addWidget(t_lbl)
        top.addStretch()
        top.addWidget(self._val_lbl)
        v.addLayout(top)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, self._steps)
        self.slider.setFixedWidth(130)
        self.slider.valueChanged.connect(self._on_slider)
        v.addWidget(self.slider)

        variable.subscribe(self._on_var)

    def _on_slider(self, ivalue):
        if self._updating:
            return
        self._updating = True
        value = self._from + ivalue * self._res
        self.var.set(round(value, 4))
        self._updating = False
        self._val_lbl.setText(f"{self.var.get():.2f}")

    def _on_var(self, value):
        self._val_lbl.setText(f"{float(value):.2f}")
        if self._updating:
            return
        self._updating = True
        ivalue = int(round((float(value) - self._from) / self._res))
        self.slider.setValue(max(0, min(self._steps, ivalue)))
        self._updating = False


class _MainWindow(QMainWindow):
    def __init__(self, app):
        super().__init__()
        self._app = app
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        paths = [u.toLocalFile() for u in urls if u.isLocalFile()]
        if paths:
            self._app._add_tracks(paths)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

    def closeEvent(self, event):
        self._app._on_close()
        event.accept()


class _ProgressDialog(QDialog):
    def __init__(self, parent, app):
        super().__init__(parent)
        self._app = app

    def closeEvent(self, event):
        if self._app.analysis_running:
            event.ignore()
        else:
            event.accept()


# ── Application principale ─────────────────────────────────────────────────────
class AngelusAudioApp:
    def __init__(self, auto_exec: bool = True, show_splash: bool = True):
        self.qt_app = QApplication.instance() or QApplication(sys.argv)
        self.qt_app.setStyleSheet(GLOBAL_QSS)

        self.window = _MainWindow(self)
        self.window.setWindowTitle("Angelus Musique Audio - Studio Multipiste")
        self.window.resize(1360, 920)
        self.window.setMinimumSize(1040, 740)
        self.root = RootShim(self.window)
        messagebox.parent = self.window
        filedialog.parent = self.window
        self._splash = None
        self.header_logo = None

        self.session = StudioSessionState()
        self.track_lanes = []
        self.segment_rows = []
        self.analysis_running = False
        self.is_recording = False
        self.record_stream = None
        self.record_chunks = []
        self.record_sr = 44100
        self.record_started_at = None
        self._record_window = None
        self._record_prompt_box = None
        self._recording_job = None
        self._progress_window = None
        self.transport = PlaybackVisualState()
        self.input_devices = []
        self.voice_preview_audio = None
        self.cache = StemCache()
        self.separation_pipeline = SeparationPipeline(self.cache, pip_cb=self._pip)
        self.ai_support_issue = self._detect_ai_support_issue()
        self.voice_presets = {
            "Naturel": {"pitch": 0.0, "presence": 0.1, "warmth": 0.0, "reverb": 0.0},
            "Narrateur": {"pitch": -0.2, "presence": 0.35, "warmth": 0.2, "reverb": 0.08},
            "Guerrier": {"pitch": -1.0, "presence": 0.45, "warmth": 0.35, "reverb": 0.05},
            "Vieil homme": {"pitch": -1.4, "presence": -0.05, "warmth": 0.4, "reverb": 0.02},
            "Jeune heroine": {"pitch": 1.2, "presence": 0.3, "warmth": -0.05, "reverb": 0.08},
            "Esprit": {"pitch": 0.8, "presence": 0.15, "warmth": -0.2, "reverb": 0.22},
            "Creature": {"pitch": -2.4, "presence": 0.55, "warmth": 0.1, "reverb": 0.12},
            "Robot": {"pitch": -0.4, "presence": 0.65, "warmth": -0.35, "reverb": 0.04},
        }

        self.input_text = StringVar("")
        self.session_text = StringVar("Aucune piste chargee")
        self.status_text = StringVar("Pret - chargez des pistes ou enregistrez une prise micro.")
        self.selection_text = StringVar("Aucune selection")
        self.segment_text = StringVar("Mix direct")
        self.track_text = StringVar("0 piste")
        self.position_text = StringVar("00:00.000 / 00:00.000")
        self.active_text = StringVar("Aucune piste active")
        self.record_device_var = StringVar("")
        self.record_name_var = StringVar("Prise voix")
        self.record_prompt_var = StringVar("Texte a lire pendant l'enregistrement...")
        self.record_status_var = StringVar("Micro pret.")
        self.record_level_var = DoubleVar(0.0)
        self.record_elapsed_var = StringVar("00:00.0")
        self.voice_preset_var = StringVar("Naturel")
        self.voice_name_var = StringVar("Voix personnage")
        self.pitch_var = DoubleVar(0.0)
        self.presence_var = DoubleVar(0.1)
        self.warmth_var = DoubleVar(0.0)
        self.reverb_var = DoubleVar(0.0)
        self.analysis_progress = DoubleVar(0)
        self.analysis_status_text = StringVar("Aucun traitement audio en cours.")
        self.analysis_voice_mode_var = StringVar("Auto")
        self.debug_text = StringVar("Mode debug inactif.")

        self._try_set_icon()
        self._build_ui()
        self._setup_shortcuts()
        self._refresh_input_devices()
        self._apply_startup_diagnostics()
        if show_splash:
            self.qt_app.setQuitOnLastWindowClosed(False)
            self._splash = AngelusSplashScreen()
            self._splash.finished.connect(self._on_splash_finished)
            self._splash.start()
        else:
            self.window.show()
        if auto_exec:
            sys.exit(self.qt_app.exec())

    def _on_splash_finished(self):
        self.window.show()
        self.qt_app.setQuitOnLastWindowClosed(True)

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+O"), self.window, activated=self._browse_files)
        QShortcut(QKeySequence(Qt.Key_Escape), self.window, activated=self._clear_selection)
        QShortcut(QKeySequence(Qt.Key_Space), self.window, activated=self._toggle_play_stop)

    def _toggle_play_stop(self):
        if self._current_playhead_sec() is not None:
            self._stop_audio()
        elif self.tracks:
            self._play_mix()

    # ── Journal / etat ─────────────────────────────────────────────────────────
    def _diag_log(self, text):
        try:
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            with open(DIAG_LOG_PATH, "a", encoding="utf-8") as f:
                f.write(f"\n[{stamp}] {text}\n")
        except Exception:
            pass

    @property
    def tracks(self):
        return self.session.tracks

    @property
    def segments(self):
        return self.session.segments

    @property
    def active_track_index(self):
        return self.session.active_track_index

    @active_track_index.setter
    def active_track_index(self, value):
        self.session.active_track_index = value

    @property
    def selection(self):
        return self.session.selection

    @selection.setter
    def selection(self, value):
        self.session.selection = value

    @property
    def drag_anchor(self):
        return self.session.drag_anchor

    @drag_anchor.setter
    def drag_anchor(self, value):
        self.session.drag_anchor = value

    @property
    def playback_job(self):
        return self.transport.playback_job

    @playback_job.setter
    def playback_job(self, value):
        self.transport.playback_job = value

    @property
    def playback_started_at(self):
        return self.transport.playback_started_at

    @playback_started_at.setter
    def playback_started_at(self, value):
        self.transport.playback_started_at = value

    @property
    def playback_duration_sec(self):
        return self.transport.playback_duration_sec

    @playback_duration_sec.setter
    def playback_duration_sec(self, value):
        self.transport.playback_duration_sec = value

    @property
    def playback_track_index(self):
        return self.transport.playback_track_index

    @playback_track_index.setter
    def playback_track_index(self, value):
        self.transport.playback_track_index = value

    @property
    def playback_start_sec(self):
        return self.transport.playback_start_sec

    @playback_start_sec.setter
    def playback_start_sec(self, value):
        self.transport.playback_start_sec = value

    @property
    def playback_mode(self):
        return self.transport.playback_mode

    @playback_mode.setter
    def playback_mode(self, value):
        self.transport.playback_mode = value

    def _detect_ai_support_issue(self):
        if sys.version_info >= (3, 13):
            return (
                "Attention : Python "
                f"{sys.version_info.major}.{sys.version_info.minor} peut etre moins stable que Python 3.11 ou 3.12 "
                "pour la separation IA sous Windows. "
                "L'analyse automatique reste autorisee et tentera la separation musique + voix distinctes detectees."
            )
        return None

    def _apply_startup_diagnostics(self):
        if self.ai_support_issue:
            self.debug_text.set(
                "Diagnostic IA :\n"
                f"{self.ai_support_issue}\n\n"
                "Le studio tentera quand meme l'analyse automatique au chargement d'un mix."
            )
            self.status_text.set(self.ai_support_issue)

    def _theme_bundle(self):
        return {
            "BG_ROOT": BG_ROOT,
            "BG_CARD_ALT": BG_CARD_ALT,
            "BG_ACCENT": BG_ACCENT,
            "TEXT": TEXT,
            "TEXT_DIM": TEXT_DIM,
            "TEXT_SOFT": TEXT_SOFT,
            "LINE": LINE,
            "GOLD": GOLD,
            "GOLD_DEEP": GOLD_DEEP,
            "TEAL": TEAL,
            "RED": RED,
            "BTN_GRAY": BTN_GRAY,
            "LANE_CTRL_WIDTH": LANE_CTRL_WIDTH,
            "LANE_HEIGHT": LANE_HEIGHT,
        }

    def _try_set_icon(self):
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            logo_path = os.path.join(base_dir, "logo.png")
            if not os.path.exists(logo_path):
                ensure_logo_file(logo_path, 256)
            self.window.setWindowIcon(QIcon(render_logo_pixmap(256)))
        except Exception:
            pass

    # ── Construction de l'interface ────────────────────────────────────────────
    def _bind_label(self, label, var):
        var.subscribe(lambda v, lbl=label: lbl.setText(str(v)))
        return label

    def _card(self, accent_color, panel=False):
        card = QFrame()
        card.setStyleSheet(
            f"QFrame#card {{ background:{BG_PANEL if panel else BG_CARD};"
            "  border-radius:12px; }"
        )
        card.setObjectName("card")
        outer = QVBoxLayout(card)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        strip = QFrame()
        strip.setFixedHeight(2)
        strip.setStyleSheet(
            f"background:{accent_color}; border-top-left-radius:12px;"
            "border-top-right-radius:12px;")
        outer.addWidget(strip)
        inner = QWidget()
        inner.setObjectName("cardInner")
        inner.setStyleSheet("QWidget#cardInner { background: transparent; }")
        outer.addWidget(inner)
        return card, inner

    def _build_ui(self):
        central = QWidget()
        self.window.setCentralWidget(central)
        wrap = QVBoxLayout(central)
        wrap.setContentsMargins(20, 14, 20, 10)
        wrap.setSpacing(10)

        self._build_header(wrap)
        self._build_session_card(wrap)
        self._build_load_bar(wrap)
        self._build_studio_card(wrap)

        self.tools_tabs = QTabWidget()
        self.tools_tabs.setDocumentMode(False)
        for tab_title, builder in (
            ("Enregistrement micro", self._build_record_card),
            ("Modificateur de voix", self._build_voice_card),
            ("Analyse IA (Stems)", self._build_analysis_card),
            ("Segments & Mix direct", self._build_segment_card),
            ("Diagnostic", self._build_debug_card),
        ):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(10, 10, 10, 10)
            page_layout.setSpacing(6)
            builder(page_layout)
            page_layout.addStretch()
            self.tools_tabs.addTab(page, tab_title)
        wrap.addWidget(self.tools_tabs)

        footer = QLabel("© 2026 Angelus Musique Audio · Glisser-deposer actif · Espace: Lecture/Stop · Ctrl+O: Ouvrir")
        footer.setStyleSheet(f"color:{TEXT_SOFT}; font-size:10px;")
        footer.setAlignment(Qt.AlignCenter)
        wrap.addWidget(footer)

    def _build_header(self, parent):
        header = QHBoxLayout()
        header.setSpacing(14)

        self.header_logo = AngelusLogoWidget(size=64, loading=False)
        self.header_logo.setToolTip("Angelus Musique Audio — Logo anime pendant le chargement et la lecture")
        header.addWidget(self.header_logo)

        block = QVBoxLayout()
        block.setSpacing(1)
        title = QLabel("ANGELUS")
        title.setStyleSheet(f"color:{TEXT}; font-size:24px; font-weight:800; letter-spacing:2px;")
        sub = QLabel("MUSIQUE · AUDIO STUDIO")
        sub.setStyleSheet(f"color:{GOLD}; font-size:11px; font-weight:700; letter-spacing:2px;")
        desc = QLabel("Studio multipiste : glisse tes pistes audio, coupe avec Muet, transforme les voix ou separe les stems par IA.")
        desc.setStyleSheet(f"color:{TEXT_SOFT}; font-size:11px;")
        block.addWidget(title)
        block.addWidget(sub)
        block.addSpacing(2)
        block.addWidget(desc)
        header.addLayout(block, 1)
        parent.addLayout(header)

    def _build_session_card(self, parent):
        card, inner = self._card(TEAL, panel=True)
        row = QHBoxLayout(inner)
        row.setContentsMargins(16, 12, 16, 14)

        left = QVBoxLayout()
        left.setSpacing(2)
        tag = QLabel("SESSION")
        tag.setStyleSheet(f"color:{TEAL}; font-size:10px; font-weight:700; letter-spacing:1px;")
        left.addWidget(tag)
        session_lbl = QLabel()
        session_lbl.setStyleSheet(f"color:{TEXT}; font-size:18px; font-weight:700;")
        self._bind_label(session_lbl, self.session_text)
        left.addWidget(session_lbl)
        status_lbl = QLabel()
        status_lbl.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        status_lbl.setWordWrap(True)
        self._bind_label(status_lbl, self.status_text)
        left.addWidget(status_lbl)
        row.addLayout(left, 1)

        for label, var, color in (
            ("Pistes", self.track_text, GOLD),
            ("Active", self.active_text, PINK),
            ("Selection", self.selection_text, BLUE),
            ("Mode", self.segment_text, TEAL),
            ("Position", self.position_text, GREEN),
        ):
            row.addWidget(self._metric_card(label, var, color))
        parent.addWidget(card)

    def _metric_card(self, title, value_var, color):
        box = QFrame()
        box.setStyleSheet(f"QFrame {{ background:{BG_CARD_ALT}; border-radius:8px; }}")
        v = QVBoxLayout(box)
        v.setContentsMargins(12, 8, 12, 8)
        v.setSpacing(2)
        t = QLabel(title)
        t.setStyleSheet(f"color:{TEXT_SOFT}; font-size:9px; font-weight:700; background:transparent;")
        val = QLabel()
        val.setStyleSheet(f"color:{color}; font-size:13px; font-weight:700; background:transparent;")
        self._bind_label(val, value_var)
        v.addWidget(t)
        v.addWidget(val)
        return box

    def _build_load_bar(self, parent):
        card, inner = self._card(GOLD)
        row = QHBoxLayout(inner)
        row.setContentsMargins(14, 8, 14, 10)
        row.setSpacing(8)

        self.input_entry = QLineEdit()
        self.input_entry.setReadOnly(True)
        self.input_entry.setPlaceholderText("Glisse des fichiers audio ici ou clique sur Ajouter des pistes (MP3, WAV, FLAC, M4A, OGG)...")
        self.input_text.subscribe(lambda v: self.input_entry.setText(str(v)))
        row.addWidget(self.input_entry, 1)

        add_btn = QPushButton("Ajouter des pistes")
        add_btn.setObjectName("primary")
        add_btn.setCursor(Qt.PointingHandCursor)
        add_btn.clicked.connect(self._browse_files)
        row.addWidget(add_btn)

        clear_btn = QPushButton("Vider")
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.clicked.connect(self._clear_tracks)
        row.addWidget(clear_btn)
        parent.addWidget(card)

    def _build_studio_card(self, parent):
        card, inner = self._card(GOLD_DEEP)
        v = QVBoxLayout(inner)
        v.setContentsMargins(14, 10, 14, 12)
        v.setSpacing(8)

        top = QHBoxLayout()
        t1 = QLabel("STUDIO MULTIPISTE")
        t1.setStyleSheet(f"color:{GOLD}; font-size:11px; font-weight:700; letter-spacing:1px;")
        t2 = QLabel("  -  Charge de vrais fichiers separes, coupe les pistes inutiles avec Muet, puis exporte directement le mix voulu.")
        t2.setStyleSheet(f"color:{TEXT_SOFT}; font-size:11px;")
        top.addWidget(t1)
        top.addWidget(t2)
        top.addStretch()
        v.addLayout(top)

        ruler_row = QHBoxLayout()
        spacer = QWidget()
        spacer.setFixedWidth(LANE_CTRL_WIDTH)
        ruler_row.addWidget(spacer)
        self.ruler = RulerWidget(self)
        ruler_row.addWidget(self.ruler, 1)
        v.addLayout(ruler_row)

        self.lane_scroll_area = QScrollArea()
        self.lane_scroll_area.setWidgetResizable(True)
        self.lane_scroll_area.setMinimumHeight(230)
        lane_host = QWidget()
        lane_host.setObjectName("laneHost")
        lane_host.setStyleSheet("QWidget#laneHost { background: transparent; }")
        self.lane_layout = QVBoxLayout(lane_host)
        self.lane_layout.setContentsMargins(0, 0, 0, 0)
        self.lane_layout.setSpacing(4)

        self.track_placeholder = QLabel(
            "Aucune piste chargee\n\nCharge plusieurs fichiers separes pour obtenir plusieurs pistes reelles visibles ici.")
        self.track_placeholder.setStyleSheet(f"color:{TEXT_SOFT}; font-size:13px;")
        self.track_placeholder.setAlignment(Qt.AlignCenter)
        self.lane_layout.addWidget(self.track_placeholder)
        self.lane_layout.addStretch()
        self.lane_scroll_area.setWidget(lane_host)
        v.addWidget(self.lane_scroll_area, 1)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        for label, is_primary, cb in (
            ("▶ Ecouter le mix", True, self._play_mix),
            ("▶ Piste active", False, self._play_active_track),
            ("▶ Selection", False, self._play_selection),
            ("■ Stop", False, self._stop_audio),
            ("Exporter le mix actif", False, self._export_mix),
            ("Exporter session runtime", False, self._export_runtime_session),
            ("Effacer selection", False, self._clear_selection),
        ):
            b = QPushButton(label)
            if is_primary:
                b.setObjectName("primary")
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(cb)
            actions.addWidget(b)
        actions.addStretch()
        v.addLayout(actions)
        parent.addWidget(card, 1)

    def _build_segment_card(self, parent):
        card, inner = self._card(ORANGE)
        v = QVBoxLayout(inner)
        v.setContentsMargins(14, 10, 14, 12)
        v.setSpacing(8)
        top = QHBoxLayout()
        t1 = QLabel("SEGMENTS & MIX DIRECT")
        t1.setStyleSheet(f"color:{ORANGE}; font-size:11px; font-weight:700; letter-spacing:1px;")
        t2 = QLabel("  -  Selectionne une zone sur une piste pour l'ajouter comme segment, ou utilise Muet pour le mix direct.")
        t2.setStyleSheet(f"color:{TEXT_SOFT}; font-size:11px;")
        top.addWidget(t1)
        top.addWidget(t2)
        top.addStretch()

        add_seg_btn = QPushButton("Ajouter la selection comme segment")
        add_seg_btn.setObjectName("primary")
        add_seg_btn.setCursor(Qt.PointingHandCursor)
        add_seg_btn.clicked.connect(self._add_selection_segment)
        top.addWidget(add_seg_btn)

        exp_seg_btn = QPushButton("Exporter segments conserves")
        exp_seg_btn.setCursor(Qt.PointingHandCursor)
        exp_seg_btn.clicked.connect(self._export_kept_segments)
        top.addWidget(exp_seg_btn)
        v.addLayout(top)

        seg_host = QWidget()
        seg_host.setObjectName("segHost")
        seg_host.setStyleSheet("QWidget#segHost { background: transparent; }")
        self.segment_layout = QVBoxLayout(seg_host)
        self.segment_layout.setContentsMargins(0, 0, 0, 0)
        self.segment_layout.setSpacing(4)
        self.segment_placeholder = QLabel("Aucun segment cree. Glisse sur une forme d'onde puis clique sur 'Ajouter la selection comme segment'.")
        self.segment_placeholder.setStyleSheet(f"color:{TEXT_SOFT}; font-size:11px;")
        self.segment_layout.addWidget(self.segment_placeholder)
        v.addWidget(seg_host)
        parent.addWidget(card)

    def _build_record_card(self, parent):
        card, inner = self._card(PINK, panel=True)
        row = QHBoxLayout(inner)
        row.setContentsMargins(14, 10, 14, 12)

        left = QVBoxLayout()
        left.setSpacing(3)
        t1 = QLabel("ENREGISTREMENT MICRO")
        t1.setStyleSheet(f"color:{PINK}; font-size:11px; font-weight:700; letter-spacing:1px;")
        left.addWidget(t1)
        t2 = QLabel("Choisis un micro, lance une prise voix ou chant, puis ajoute directement la prise comme nouvelle piste du studio.")
        t2.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        t2.setWordWrap(True)
        left.addWidget(t2)

        form = QHBoxLayout()
        form.setSpacing(8)
        lbl = QLabel("Micro")
        lbl.setStyleSheet(f"color:{TEXT_SOFT}; font-size:10px; font-weight:700;")
        form.addWidget(lbl)
        self.record_device_combo = QComboBox()
        self.record_device_combo.setMinimumWidth(320)
        self.record_device_combo.currentTextChanged.connect(
            lambda text: self.record_device_var.set(text))
        form.addWidget(self.record_device_combo)
        refresh_btn = QPushButton("Actualiser les micros")
        refresh_btn.setCursor(Qt.PointingHandCursor)
        refresh_btn.clicked.connect(
            lambda: self._refresh_input_devices(allow_install=True, interactive=True))
        form.addWidget(refresh_btn)
        lbl2 = QLabel("Nom de la prise")
        lbl2.setStyleSheet(f"color:{TEXT_SOFT}; font-size:10px; font-weight:700;")
        form.addWidget(lbl2)
        name_edit = QLineEdit(self.record_name_var.get())
        name_edit.setFixedWidth(180)
        name_edit.textChanged.connect(lambda text: self.record_name_var.set(text))
        form.addWidget(name_edit)
        form.addStretch()
        left.addLayout(form)
        row.addLayout(left, 1)

        right = QHBoxLayout()
        right.setSpacing(8)
        self.record_prompt_btn = QPushButton("Ouvrir le texte")
        self.record_prompt_btn.setCursor(Qt.PointingHandCursor)
        self.record_prompt_btn.clicked.connect(self._open_recording_window)
        right.addWidget(self.record_prompt_btn)
        self.record_btn = QPushButton("Demarrer l'enregistrement")
        self.record_btn.setObjectName("primary")
        self.record_btn.setCursor(Qt.PointingHandCursor)
        self.record_btn.clicked.connect(self._start_recording)
        right.addWidget(self.record_btn)
        self.stop_record_btn = QPushButton("Arreter et ajouter la piste")
        self.stop_record_btn.setCursor(Qt.PointingHandCursor)
        self.stop_record_btn.clicked.connect(self._stop_recording)
        self.stop_record_btn.setEnabled(False)
        right.addWidget(self.stop_record_btn)
        row.addLayout(right)
        parent.addWidget(card)

    def _build_voice_card(self, parent):
        card, inner = self._card(BLUE, panel=True)
        row = QHBoxLayout(inner)
        row.setContentsMargins(14, 10, 14, 12)

        left = QVBoxLayout()
        left.setSpacing(3)
        t1 = QLabel("MODIFICATEUR DE VOIX")
        t1.setStyleSheet(f"color:{BLUE}; font-size:11px; font-weight:700; letter-spacing:1px;")
        left.addWidget(t1)
        t2 = QLabel("Transforme la piste active pour coller a un personnage : narration, creature, robot, guerrier, heroine, etc.")
        t2.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        left.addWidget(t2)

        row1 = QHBoxLayout()
        row1.setSpacing(8)
        lbl = QLabel("Preset")
        lbl.setStyleSheet(f"color:{TEXT_SOFT}; font-size:10px; font-weight:700;")
        row1.addWidget(lbl)
        self.voice_preset_combo = QComboBox()
        self.voice_preset_combo.addItems(list(self.voice_presets.keys()))
        self.voice_preset_combo.currentTextChanged.connect(
            lambda text: (self.voice_preset_var.set(text), self._apply_voice_preset()))
        row1.addWidget(self.voice_preset_combo)
        apply_btn = QPushButton("Appliquer le preset")
        apply_btn.setCursor(Qt.PointingHandCursor)
        apply_btn.clicked.connect(self._apply_voice_preset)
        row1.addWidget(apply_btn)
        lbl2 = QLabel("Nom de sortie")
        lbl2.setStyleSheet(f"color:{TEXT_SOFT}; font-size:10px; font-weight:700;")
        row1.addWidget(lbl2)
        voice_name_edit = QLineEdit(self.voice_name_var.get())
        voice_name_edit.setFixedWidth(200)
        voice_name_edit.textChanged.connect(lambda text: self.voice_name_var.set(text))
        row1.addWidget(voice_name_edit)
        row1.addStretch()
        left.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(10)
        row2.addWidget(FloatSlider("Pitch", self.pitch_var, -6.0, 6.0))
        row2.addWidget(FloatSlider("Presence", self.presence_var, -1.0, 1.0))
        row2.addWidget(FloatSlider("Warmth", self.warmth_var, -1.0, 1.0))
        row2.addWidget(FloatSlider("Reverb", self.reverb_var, 0.0, 0.5))
        row2.addStretch()
        left.addLayout(row2)
        row.addLayout(left, 1)

        right = QHBoxLayout()
        right.setSpacing(8)
        b1 = QPushButton("Ecouter la voix modifiee")
        b1.setCursor(Qt.PointingHandCursor)
        b1.clicked.connect(self._preview_voice_modifier)
        right.addWidget(b1)
        b2 = QPushButton("Creer une nouvelle piste modifiee")
        b2.setObjectName("primary")
        b2.setCursor(Qt.PointingHandCursor)
        b2.clicked.connect(self._render_voice_modifier)
        right.addWidget(b2)
        row.addLayout(right)
        parent.addWidget(card)

    def _build_analysis_card(self, parent):
        card, inner = self._card(ORANGE, panel=True)
        row = QHBoxLayout(inner)
        row.setContentsMargins(14, 10, 14, 12)

        left = QVBoxLayout()
        left.setSpacing(3)
        t1 = QLabel("ANALYSE IA OPTIONNELLE")
        t1.setStyleSheet(f"color:{ORANGE}; font-size:11px; font-weight:700; letter-spacing:1px;")
        left.addWidget(t1)
        t2 = QLabel("Si tu n'as qu'un mix unique, l'IA peut tenter de fabriquer quelques stems qui seront ensuite ajoutes comme nouvelles pistes.")
        t2.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        left.addWidget(t2)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(8)
        lbl = QLabel("Nombre de pistes voix")
        lbl.setStyleSheet(f"color:{TEXT_SOFT}; font-size:10px; font-weight:700;")
        mode_row.addWidget(lbl)
        voice_mode_combo = QComboBox()
        voice_mode_combo.addItems(["Auto", "1", "2", "3", "4"])
        voice_mode_combo.currentTextChanged.connect(
            lambda text: self.analysis_voice_mode_var.set(text))
        mode_row.addWidget(voice_mode_combo)
        note = QLabel("Le nombre choisi concerne seulement les voix. La piste musique est toujours creee a part.")
        note.setStyleSheet(f"color:{TEXT_DIM}; font-size:10px;")
        mode_row.addWidget(note)
        mode_row.addStretch()
        left.addLayout(mode_row)

        self.analysis_bar = QProgressBar()
        self.analysis_bar.setRange(0, 100)
        self.analysis_progress.subscribe(
            lambda v: self.analysis_bar.setValue(int(float(v))))
        left.addWidget(self.analysis_bar)

        analysis_lbl = QLabel()
        analysis_lbl.setStyleSheet(f"color:{GOLD}; font-size:11px; font-weight:700;")
        analysis_lbl.setWordWrap(True)
        self._bind_label(analysis_lbl, self.analysis_status_text)
        left.addWidget(analysis_lbl)
        row.addLayout(left, 1)

        self.analysis_btn = QPushButton("Analyser le mix actif")
        self.analysis_btn.setObjectName("primary")
        self.analysis_btn.setCursor(Qt.PointingHandCursor)
        self.analysis_btn.clicked.connect(self._start_analysis)
        row.addWidget(self.analysis_btn, 0, Qt.AlignRight | Qt.AlignVCenter)
        parent.addWidget(card)

    def _build_debug_card(self, parent):
        card, inner = self._card(BLUE)
        v = QVBoxLayout(inner)
        v.setContentsMargins(14, 10, 14, 12)
        t1 = QLabel("MODE DEBUG IA")
        t1.setStyleSheet(f"color:{BLUE}; font-size:11px; font-weight:700; letter-spacing:1px;")
        v.addWidget(t1)
        dbg = QLabel()
        dbg.setStyleSheet(f"color:{TEXT_DIM}; font-size:10px; font-family:Consolas;")
        dbg.setWordWrap(True)
        self._bind_label(dbg, self.debug_text)
        v.addWidget(dbg)
        parent.addWidget(card)

    # ── Dependances ────────────────────────────────────────────────────────────
    def _package_import_name(self, pkg_name: str) -> str:
        import_names = {
            "imageio-ffmpeg": "imageio_ffmpeg",
        }
        return import_names.get(pkg_name, pkg_name.replace("-", "_"))

    def _has_package(self, pkg_name: str) -> bool:
        return importlib.util.find_spec(self._package_import_name(pkg_name)) is not None

    def _ensure_packages(self, packages, action_label: str) -> None:
        missing = [pkg for pkg in packages if not self._has_package(pkg)]
        try:
            for pkg_name in packages:
                self._pip(pkg_name)
        except RuntimeError as exc:
            pkg_text = ", ".join(missing or packages)
            raise RuntimeError(
                f"{action_label} impossible dans l'environnement actuel.\n\n"
                f"Dependances concernees : {pkg_text}\n\n"
                f"Log detaille :\n{DIAG_LOG_PATH}\n\n"
                f"Detail technique :\n{exc}"
            ) from exc

    def _pip(self, pkg_name):
        import_name = self._package_import_name(pkg_name)
        self._append_diag_log(f"[PIP] verification package={pkg_name} import={import_name} python={sys.executable}")
        self.root.after(0, lambda pkg_name=pkg_name: self.analysis_status_text.set(f"Preparation audio : verification de {pkg_name}..."))
        try:
            __import__(import_name)
            self._append_diag_log(f"[PIP] deja disponible package={pkg_name}")
            self.root.after(0, lambda pkg_name=pkg_name: self.analysis_status_text.set(f"Composant audio pret : {pkg_name}."))
        except ImportError:
            self.root.after(0, lambda pkg_name=pkg_name: self.analysis_status_text.set(f"Telechargement audio en cours : {pkg_name}..."))
            creationflags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") and platform.system() == "Windows" else 0
            proc = subprocess.run(
                [sys.executable, "-m", "pip", "install", pkg_name, "--quiet"],
                capture_output=True,
                text=True,
                check=False,
                creationflags=creationflags,
            )
            self._append_diag_log(
                "[PIP] installation tentee\n"
                f"package={pkg_name}\n"
                f"returncode={proc.returncode}\n"
                f"stdout={proc.stdout[-1200:] if proc.stdout else ''}\n"
                f"stderr={proc.stderr[-1200:] if proc.stderr else ''}"
            )
            try:
                __import__(import_name)
                self._append_diag_log(f"[PIP] installation validee package={pkg_name}")
                self.root.after(0, lambda pkg_name=pkg_name: self.analysis_status_text.set(f"Telechargement termine : {pkg_name} pret."))
            except ImportError as exc:
                detail = (proc.stderr or proc.stdout or "").strip()
                if len(detail) > 800:
                    detail = detail[-800:]
                self._append_diag_log(f"[PIP] ECHEC package={pkg_name} detail={detail or str(exc)}")
                raise RuntimeError(
                    "Impossible d'installer automatiquement une dependance audio necessaire.\n\n"
                    f"Package : {pkg_name}\n\n"
                    f"Un log detaille a ete ecrit ici :\n{DIAG_LOG_PATH}\n\n"
                    f"Details :\n{detail or str(exc)}"
                ) from exc

    def _append_diag_log(self, text: str) -> None:
        try:
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            with open(DIAG_LOG_PATH, "a", encoding="utf-8") as f:
                f.write(f"\n[{stamp}] {text}\n")
        except Exception:
            pass

    # ── Chargement des pistes ──────────────────────────────────────────────────
    def _browse_files(self):
        paths = filedialog.askopenfilenames(title="Choisir une ou plusieurs pistes audio", filetypes=[("Fichiers audio", "*.mp3 *.wav *.flac *.m4a *.ogg *.aac"), ("Tous les fichiers", "*.*")])
        if paths:
            self._add_tracks(paths)

    def _ensure_audio_io_ready(self, need_numpy=False):
        packages = ["soundfile"]
        if need_numpy:
            packages.append("numpy")
        self._ensure_packages(packages, "Chargement ou export audio")

    def _read_audio_with_fallback(self, path, sf, np):
        try:
            data, sr = sf.read(path, always_2d=True)
            return data.astype(np.float32), int(sr)
        except Exception as primary_exc:
            try:
                import tempfile
                import imageio_ffmpeg
                ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                    tmp_wav = tmp.name
                try:
                    cmd = [
                        ffmpeg_exe, "-y", "-i", path,
                        "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2", tmp_wav,
                    ]
                    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
                    if res.returncode != 0 or not os.path.isfile(tmp_wav):
                        raise primary_exc
                    data, sr = sf.read(tmp_wav, always_2d=True)
                    return data.astype(np.float32), int(sr)
                finally:
                    if os.path.exists(tmp_wav):
                        os.remove(tmp_wav)
            except Exception:
                raise primary_exc

    def _add_tracks(self, paths):
        self._ensure_audio_io_ready(need_numpy=True)
        import numpy as np
        import soundfile as sf

        track_count_before = len(self.tracks)
        failures = []
        for path in paths:
            if not os.path.isfile(path):
                continue
            try:
                data, sr = self._read_audio_with_fallback(path, sf, np)
                mono = data.mean(axis=1)
                preview = self._build_preview_peaks(mono)
                source_label = os.path.basename(path)
                if track_count_before == 0 and len(paths) == 1:
                    source_label = "Mix source original"
                self.session.append_track(
                    Path(path).stem,
                    source_label,
                    path,
                    data,
                    sr,
                    preview,
                )
            except Exception as exc:
                failures.append(f"{os.path.basename(path)} : {exc}")

        if self.tracks:
            self.input_text.set(" | ".join(os.path.basename(p) for p in paths[:4]) + (" ..." if len(paths) > 4 else ""))
            self.session_text.set(f"{len(self.tracks)} piste(s) chargee(s)")
            self.status_text.set("Pistes chargees. Clique la piste que tu veux editer directement dans la vue studio.")
            self._rebuild_lanes()
            if self.active_track_index is None:
                self._set_active_track(0)
            self._refresh_track_summary()
            self._draw_ruler()
            if len(paths) == 1 and track_count_before == 0:
                self._append_diag_log(f"[ANALYZE] auto_trigger source={paths[0]}")
                self.status_text.set("Mix source charge. Analyse IA automatique en preparation pour creer les sous-pistes...")
                self.root.after(150, self._auto_analyze_current_mix)

        if failures:
            messagebox.showwarning("Certaines pistes n'ont pas pu etre chargees", "\n".join(failures[:8]))

    def _auto_analyze_current_mix(self):
        track = self._get_active_track()
        if track is None or self.analysis_running:
            return
        if not track.get("path"):
            return
        lower_name = track["name"].lower()
        generated_markers = (
            "_piste_instrumentale",
            "_piste_voix",
            "_piste_voix_homme",
            "_piste_voix_femme",
            "_musique",
            "_voix",
        )
        if any(marker in lower_name for marker in generated_markers):
            return
        self._start_analysis()

    def _clear_tracks(self):
        self._stop_audio()
        self.session.clear()
        self.input_text.set("")
        self.session_text.set("Aucune piste chargee")
        self.status_text.set("Pret - chargez des pistes ou enregistrez une prise micro.")
        self.selection_text.set("Aucune selection")
        self.segment_text.set("Mix direct")
        self.track_text.set("0 piste")
        self.position_text.set("00:00.000 / 00:00.000")
        self.active_text.set("Aucune piste active")
        self.debug_text.set("Mode debug inactif.")
        for lane in self.track_lanes:
            lane.destroy()
        self.track_lanes.clear()
        self.track_placeholder.setVisible(True)
        for row in self.segment_rows:
            row.destroy()
        self.segment_rows.clear()
        self.segments.clear()
        self.segment_placeholder.setVisible(True)
        self._draw_ruler()

    def _remove_track(self, index):
        self.session.remove_track(index)
        self._rebuild_lanes()
        if self.tracks and self.active_track_index is None:
            self._set_active_track(0)
        elif not self.tracks:
            self.active_text.set("Aucune piste active")
            self.selection_text.set("Aucune selection")
            self.position_text.set("00:00.000 / 00:00.000")
        self._refresh_track_summary()
        self._refresh_segment_summary()
        self._draw_ruler()

    def _rebuild_segment_rows(self):
        for row in self.segment_rows:
            row.destroy()
        self.segment_rows.clear()
        self.segments.clear()

    def _rebuild_lanes(self):
        for lane in self.track_lanes:
            lane.destroy()
        self.track_lanes.clear()
        self.track_placeholder.setVisible(not self.tracks)
        for index, track in enumerate(self.tracks):
            lane = TrackLane(self.lane_layout, track, index, self, self._theme_bundle())
            # Inserer avant le stretch final
            self.lane_layout.removeWidget(lane.frame)
            self.lane_layout.insertWidget(self.lane_layout.count() - 1, lane.frame)
            self.track_lanes.append(lane)
        self._redraw_lanes()

    def _set_active_track(self, index):
        if index < 0 or index >= len(self.tracks):
            return
        previous_index = self.active_track_index
        self.active_track_index = index
        self.selection = None
        self.drag_anchor = None
        track = self.tracks[index]
        self.active_text.set(track["name"])
        self.selection_text.set("Aucune selection")
        self.position_text.set(f"00:00.000 / {self._fmt_time(track['duration_sec'])}")
        self.status_text.set(f"Piste active : {track['name']}. Coupe les autres pistes avec Muet puis exporte le mix si besoin.")
        self._redraw_lanes({i for i in (previous_index, index) if i is not None})

    def _get_active_track(self):
        return get_active_track(self.tracks, self.active_track_index)

    def _get_max_duration(self):
        return get_max_duration(self.tracks)

    def _lane_usable_width(self, width, duration_sec):
        return lane_usable_width(width, duration_sec, self._get_max_duration())

    def _draw_ruler(self):
        self.ruler.update()

    # ── Selection dans les pistes ──────────────────────────────────────────────
    def _on_lane_press(self, index, x, width):
        self._set_active_track(index)
        track = self.tracks[index]
        sample = self._x_to_sample(x, width, track["total_samples"], track["duration_sec"])
        self.drag_anchor = sample
        self.selection = {"track_index": index, "start_sample": sample, "end_sample": sample}
        self._update_selection_text()
        self._redraw_lanes({index})

    def _on_lane_drag(self, index, x, width):
        if self.drag_anchor is None or self.active_track_index != index:
            return
        track = self.tracks[index]
        current = self._x_to_sample(x, width, track["total_samples"], track["duration_sec"])
        self.selection = {"track_index": index, "start_sample": self.drag_anchor, "end_sample": current}
        self._update_selection_text()
        self._redraw_lanes({index})

    def _on_lane_release(self, index, x, width):
        if self.drag_anchor is None or self.active_track_index != index:
            return
        track = self.tracks[index]
        current = self._x_to_sample(x, width, track["total_samples"], track["duration_sec"])
        start = min(self.drag_anchor, current)
        end = max(self.drag_anchor, current)
        self.drag_anchor = None
        if end - start < max(1, int(track["sr"] * 0.05)):
            self.selection = None
            self.selection_text.set("Selection trop courte")
            self.position_text.set(f"00:00.000 / {self._fmt_time(track['duration_sec'])}")
        else:
            self.selection = {"track_index": index, "start_sample": start, "end_sample": end}
            self._update_selection_text()
            self.position_text.set(f"{self._fmt_time(start / track['sr'])} / {self._fmt_time(end / track['sr'])}")
        self._redraw_lanes({index})

    def _update_selection_text(self):
        track = None
        if self.selection:
            track = self.tracks[self.selection["track_index"]]
        self.selection_text.set(selection_label(self.selection, track, self._fmt_time))

    def _redraw_lanes(self, indexes=None):
        if indexes is None:
            for lane in self.track_lanes:
                lane.redraw()
            return
        target = set(indexes)
        for lane in self.track_lanes:
            if lane.index in target:
                lane.redraw()

    # ── Tete de lecture ────────────────────────────────────────────────────────
    def _current_playhead_sec(self):
        if self.playback_started_at is None:
            return None
        elapsed = max(0.0, time.time() - self.playback_started_at)
        return min(self.playback_start_sec + elapsed, self.playback_start_sec + self.playback_duration_sec)

    def _start_playhead(self, track_index, start_sec, duration_sec):
        self._stop_playhead()
        self.playback_track_index = track_index
        self.playback_start_sec = max(0.0, float(start_sec))
        self.playback_duration_sec = max(0.0, float(duration_sec))
        self.playback_started_at = time.time()
        if self.header_logo is not None:
            self.header_logo.set_active(True)
        self._tick_playhead()

    def _tick_playhead(self):
        playhead_sec = self._current_playhead_sec()
        if playhead_sec is None:
            return
        track = self.tracks[self.playback_track_index] if self.playback_track_index is not None and 0 <= self.playback_track_index < len(self.tracks) else self._get_active_track()
        if track is not None:
            self.position_text.set(f"{self._fmt_time(playhead_sec)} / {self._fmt_time(track['duration_sec'])}")
        self._draw_ruler()
        if self.playback_track_index is not None:
            self._redraw_lanes({self.playback_track_index})
        if playhead_sec >= self.playback_start_sec + self.playback_duration_sec:
            self._stop_playhead(reset_position=False)
            return
        self.playback_job = self.root.after(50, self._tick_playhead)

    def _stop_playhead(self, reset_position=True):
        previous_track_index = self.playback_track_index
        if self.playback_job is not None:
            self.root.after_cancel(self.playback_job)
        self.transport.reset()
        if self.header_logo is not None:
            self.header_logo.set_active(False)
        if reset_position:
            track = self._get_active_track()
            if track is None:
                self.position_text.set("00:00.000 / 00:00.000")
            else:
                self.position_text.set(f"00:00.000 / {self._fmt_time(track['duration_sec'])}")
        self._draw_ruler()
        if previous_track_index is not None:
            self._redraw_lanes({previous_track_index})

    def _finish_playback_visual(self, status_message):
        self.status_text.set(status_message)
        self._stop_playhead(reset_position=False)

    def _clear_selection(self):
        self.selection = None
        self.drag_anchor = None
        self.selection_text.set("Aucune selection")
        track = self._get_active_track()
        if track is None:
            self.position_text.set("00:00.000 / 00:00.000")
        else:
            self.position_text.set(f"00:00.000 / {self._fmt_time(track['duration_sec'])}")
        if self.active_track_index is not None:
            self._redraw_lanes({self.active_track_index})

    def _sample_to_x(self, sample_index, width, total_samples, duration_sec):
        return sample_to_x(sample_index, width, total_samples, duration_sec, self._get_max_duration())

    def _x_to_sample(self, x, width, total_samples, duration_sec):
        return x_to_sample(x, width, total_samples, duration_sec, self._get_max_duration())

    # ── Lecture ────────────────────────────────────────────────────────────────
    def _play_track(self, index):
        if index < 0 or index >= len(self.tracks):
            return
        track = self.tracks[index]
        self._play_array(track["audio"], track["sr"], f"Lecture de la piste {track['name']}...", track_index=index, start_sec=0.0)

    def _toggle_track_mute(self, index, muted):
        if index < 0 or index >= len(self.tracks):
            return
        self.tracks[index]["muted"] = bool(muted)
        state = "muette" if muted else "active"
        self.status_text.set(f"Piste {self.tracks[index]['name']} : {state}.")
        if 0 <= index < len(self.track_lanes):
            self.track_lanes[index].refresh_mute_btn()
        self._redraw_lanes({index})
        if self.playback_mode in {"mix", "mix_selection"} and self.playback_started_at is not None:
            current_sec = self._current_playhead_sec()
            if current_sec is not None:
                self._restart_mix_playback(current_sec)

    def _play_active_track(self):
        track = self._get_active_track()
        if track is None:
            messagebox.showinfo("Lecture", "Selectionne d'abord une piste.")
            return
        self._play_array(track["audio"], track["sr"], f"Lecture de la piste active {track['name']}...", track_index=self.active_track_index, start_sec=0.0)

    def _play_selection(self):
        info = self._get_selection_data()
        if info is None:
            messagebox.showinfo("Lecture", "Fais d'abord une selection dans une piste.")
            return
        track, data, start, _end = info
        self._play_array(data, track["sr"], f"Lecture de la selection de {track['name']}...", track_index=self.selection["track_index"], start_sec=start / track["sr"])

    def _play_segment(self, segment):
        track = self.tracks[segment["track_index"]]
        data = track["audio"][segment["start_sample"]:segment["end_sample"]]
        self._play_array(data, track["sr"], f"Lecture de {segment['name']}...", track_index=segment["track_index"], start_sec=segment["start_sec"])

    def _get_mixdown_audio(self, selection_only=False, offset_sec=0.0):
        active_tracks = [track for track in self.tracks if not track.get("muted", False)]
        if not active_tracks:
            raise RuntimeError("Aucune piste active dans le mix. Retire au moins un mode muet.")
        self._diag_log(
            "[MIX] build "
            f"selection_only={selection_only} offset_sec={offset_sec:.3f} "
            f"active={[track.get('name', '') for track in active_tracks]} "
            f"muted={[track.get('name', '') for track in self.tracks if track.get('muted', False)]}"
        )

        sr = active_tracks[0]["sr"]
        if any(track["sr"] != sr for track in active_tracks):
            raise RuntimeError("Le mix automatique exige que toutes les pistes aient la meme frequence d'echantillonnage.")

        selection_range = None
        base_start_sec = 0.0
        if selection_only:
            info = self._get_selection_data()
            if info is None:
                raise RuntimeError("Fais d'abord une selection pour exporter ou ecouter un mix de selection.")
            _track, _data, start, end = info
            selection_range = (start, end)
            base_start_sec = start / sr

        total_samples = 0
        offset_samples = max(0, int(round(offset_sec * sr)))
        if selection_range is not None:
            total_samples = max(0, (selection_range[1] - selection_range[0]) - offset_samples)
        else:
            total_samples = max(0, max(track["audio"].shape[0] for track in active_tracks) - offset_samples)
        if total_samples <= 0:
            raise RuntimeError("Le mix ne contient aucun echantillon exploitable.")

        import numpy as np

        channel_count = max(track["audio"].shape[1] if track["audio"].ndim > 1 else 1 for track in active_tracks)
        mix = np.zeros((total_samples, channel_count), dtype=np.float32)

        for track in active_tracks:
            audio = track["audio"]
            if audio.ndim == 1:
                audio = audio.reshape(-1, 1)
            if audio.shape[1] < channel_count:
                audio = np.repeat(audio, channel_count, axis=1)
            if selection_range is not None:
                start, end = selection_range
                start = min(start + offset_samples, audio.shape[0])
                end = min(end, audio.shape[0])
                chunk = audio[start:end]
            else:
                chunk = audio[offset_samples:]
            if len(chunk) == 0:
                continue
            mix[: len(chunk)] += chunk.astype(np.float32)

        peak = float(np.max(np.abs(mix))) if mix.size else 0.0
        if peak > 1.0:
            mix /= peak

        start_sec = base_start_sec + offset_sec
        mix = prepare_mix_output(mix, sr, normalize=False)
        self._diag_log(
            "[MIX] result "
            f"sr={sr} total_samples={total_samples} channels={channel_count} "
            f"start_sec={start_sec:.3f} peak_before_prepare={peak:.4f}"
        )
        return mix, sr, start_sec

    def _restart_mix_playback(self, current_sec):
        selection_only = self.playback_mode == "mix_selection"
        offset_sec = max(0.0, current_sec)
        if selection_only and self.selection:
            track = self.tracks[self.selection["track_index"]]
            base_start_sec = min(self.selection["start_sample"], self.selection["end_sample"]) / track["sr"]
            offset_sec = max(0.0, current_sec - base_start_sec)
        try:
            data, sr, start_sec = self._get_mixdown_audio(selection_only=selection_only, offset_sec=offset_sec)
            label = "Lecture du mix de selection..." if selection_only else "Lecture du mix courant..."
            self._play_array(data, sr, label, track_index=None, start_sec=start_sec, playback_mode=self.playback_mode)
        except Exception as exc:
            messagebox.showerror("Mix", str(exc))

    def _play_mix(self):
        try:
            data, sr, start_sec = self._get_mixdown_audio(selection_only=False)
            active_names = [track.get("name", "") for track in self.tracks if not track.get("muted", False)]
            label = f"Lecture de toutes les pistes actives ({len(active_names)})..."
            playback_mode = "mix"
            self._diag_log(f"[MIX] play sr={sr} samples={len(data)} start_sec={start_sec:.3f}")
            self._play_array(data, sr, label, track_index=None, start_sec=start_sec, playback_mode=playback_mode)
        except Exception as exc:
            messagebox.showerror("Mix", str(exc))

    def _export_mix(self):
        try:
            data, sr, _start_sec = self._get_mixdown_audio(selection_only=False)
        except Exception as exc:
            messagebox.showerror("Export mix", str(exc))
            return

        base_name = "mix_courant.wav"
        out_path = filedialog.asksaveasfilename(
            title="Exporter le mix",
            defaultextension=".wav",
            initialfile=base_name,
            filetypes=[("WAV", "*.wav")],
        )
        if not out_path:
            return
        try:
            self._ensure_audio_io_ready()
            import soundfile as sf

            export_audio_file(sf, out_path, data, sr)
            self._diag_log(
                f"[MIX] export out={out_path} sr={sr} samples={len(data)} "
                f"active={[track.get('name', '') for track in self.tracks if not track.get('muted', False)]}"
            )
            self.status_text.set(f"Mix exporte : {os.path.basename(out_path)}")
        except Exception as exc:
            messagebox.showerror("Export mix", str(exc))

    def _export_runtime_session(self):
        if not self.tracks:
            messagebox.showinfo("Runtime", "Charge d'abord au moins une piste.")
            return
        out_path = filedialog.asksaveasfilename(
            title="Exporter la session runtime",
            defaultextension=".json",
            initialfile="angelus_audio_runtime_session.json",
            filetypes=[("JSON", "*.json")],
        )
        if not out_path:
            return
        try:
            manifest = build_runtime_manifest(self.session_text.get(), self.tracks, self.segments)
            write_runtime_manifest(out_path, manifest)
            self.status_text.set(
                "Session runtime exportee. Les pistes et segments sont ancres sur le root time."
            )
        except Exception as exc:
            messagebox.showerror("Runtime", str(exc))

    def _play_array(self, data, sr, status_message, track_index=None, start_sec=0.0, playback_mode="track"):
        self._ensure_packages(["sounddevice"], "Lecture audio")
        def worker():
            try:
                import sounddevice as sd
                self.root.after(0, lambda: self.status_text.set(status_message))
                duration_sec = len(data) / sr if sr else 0.0
                if track_index is not None:
                    self.root.after(0, lambda: self._start_playhead(track_index, start_sec, duration_sec))
                play_block(sd, data, sr)
                self.root.after(0, lambda: self._finish_playback_visual("Lecture terminee."))
            except Exception as exc:
                self.root.after(0, self._stop_playhead)
                self.root.after(0, lambda exc=exc: messagebox.showerror("Lecture", str(exc)))
        self._stop_audio()
        self.playback_mode = playback_mode
        self.playback_start_sec = max(0.0, float(start_sec))
        self.playback_duration_sec = len(data) / sr if sr else 0.0
        self.playback_started_at = time.time()
        self.playback_track_index = track_index
        if track_index is None and self.playback_duration_sec > 0:
            self.root.after(0, self._tick_playhead)
        threading.Thread(target=worker, daemon=True).start()

    def _stop_audio(self):
        try:
            import sounddevice as sd
            stop_playback(sd)
        except Exception:
            pass
        self._stop_playhead()

    # ── Segments ───────────────────────────────────────────────────────────────
    def _get_selection_data(self):
        if not self.selection:
            return None
        track = self.tracks[self.selection["track_index"]]
        start = min(self.selection["start_sample"], self.selection["end_sample"])
        end = max(self.selection["start_sample"], self.selection["end_sample"])
        if end <= start:
            return None
        return track, track["audio"][start:end], start, end

    def _add_selection_segment(self):
        info = self._get_selection_data()
        if info is None:
            messagebox.showinfo("Segment", "Fais d'abord une selection dans une piste.")
            return
        track, _data, start, end = info
        segment = build_segment_entry(
            f"Segment {len(self.segments) + 1}",
            self.selection["track_index"],
            track["name"],
            start,
            end,
            track["sr"],
        )
        self.segments.append(segment)
        self.segment_placeholder.setVisible(False)
        self.segment_rows.append(SegmentRow(self.segment_layout, segment, self, self._theme_bundle()))
        self._refresh_segment_summary()
        self.status_text.set(f"{segment['name']} cree sur la piste {track['name']}.")

    def _refresh_track_summary(self):
        self.track_text.set(track_summary_label(len(self.tracks)))

    def _refresh_segment_summary(self):
        self.segment_text.set("Mix direct")

    def _focus_segment(self, segment):
        self._set_active_track(segment["track_index"])
        self.selection = {"track_index": segment["track_index"], "start_sample": segment["start_sample"], "end_sample": segment["end_sample"]}
        self._update_selection_text()
        self.position_text.set(f"{self._fmt_time(segment['start_sec'])} / {self._fmt_time(segment['end_sec'])}")
        self._redraw_lanes()

    def _export_single_segment(self, segment):
        track = self.tracks[segment["track_index"]]
        out_path = filedialog.asksaveasfilename(title="Exporter le segment", defaultextension=".wav", initialfile=f"{track['name']}_{segment['name'].replace(' ', '_')}.wav", filetypes=[("WAV", "*.wav")])
        if not out_path:
            return
        try:
            self._ensure_audio_io_ready()
            import soundfile as sf
            export_audio_file(sf, out_path, track["audio"][segment["start_sample"]:segment["end_sample"]], track["sr"])
            self.status_text.set(f"Segment exporte : {os.path.basename(out_path)}")
        except Exception as exc:
            messagebox.showerror("Export", str(exc))

    def _export_track(self, index):
        if index < 0 or index >= len(self.tracks):
            return
        track = self.tracks[index]
        initial_name = f"{track['name'].replace(' ', '_')}.wav"
        out_path = filedialog.asksaveasfilename(
            title="Exporter la piste",
            defaultextension=".wav",
            initialfile=initial_name,
            filetypes=[("WAV", "*.wav")],
        )
        if not out_path:
            return
        try:
            self._ensure_audio_io_ready()
            import soundfile as sf

            export_audio_file(sf, out_path, track["audio"], track["sr"])
            track["path"] = out_path
            track["display_source"] = os.path.basename(out_path)
            self.status_text.set(f"Piste exportee : {os.path.basename(out_path)}")
            self._rebuild_lanes()
        except Exception as exc:
            messagebox.showerror("Export piste", str(exc))

    def _rename_track(self, index):
        if index < 0 or index >= len(self.tracks):
            return
        track = self.tracks[index]
        new_name = simpledialog.askstring(
            "Renommer la piste",
            "Nouveau nom pour cette piste :",
            initialvalue=track["name"],
            parent=self.window,
        )
        if new_name is None:
            return
        new_name = new_name.strip()
        if not new_name:
            messagebox.showinfo("Renommage", "Le nom de la piste ne peut pas etre vide.")
            return
        old_name, new_name = self.session.rename_track(index, new_name)
        if self.active_track_index == index:
            self.active_text.set(new_name)
        self.status_text.set(f"Piste renommee : {old_name} -> {new_name}")
        self._rebuild_lanes()
        self._refresh_segment_summary()

    def _export_kept_segments(self):
        kept = [row.segment for row in self.segment_rows if row.keep_var.get()]
        if not kept:
            messagebox.showinfo("Export", "Aucun segment conserve a exporter.")
            return
        out_dir = filedialog.askdirectory(title="Choisir le dossier de sortie")
        if not out_dir:
            return
        try:
            self._ensure_audio_io_ready()
            import soundfile as sf
            payload = []
            for index, segment in enumerate(kept, start=1):
                track = self.tracks[segment["track_index"]]
                file_name = f"{track['name']}_segment_{index:02d}.wav"
                payload.append((file_name, track["audio"][segment["start_sample"]:segment["end_sample"]], track["sr"]))
            export_segments_to_dir(sf, out_dir, payload)
            self.status_text.set(f"{len(kept)} segment(s) exporte(s).")
            if messagebox.askyesno("Export termine", f"{len(kept)} segment(s) exportes dans :\n\n{out_dir}\n\nOuvrir le dossier ?", icon="info"):
                self._open_folder(out_dir)
        except Exception as exc:
            messagebox.showerror("Export", str(exc))

    # ── Micro ──────────────────────────────────────────────────────────────────
    def _set_input_devices(self, devices):
        self.input_devices = devices
        names = [label for _index, label in devices]
        self.record_device_combo.blockSignals(True)
        self.record_device_combo.clear()
        self.record_device_combo.addItems(names)
        self.record_device_combo.blockSignals(False)
        self.record_device_var.set(names[0] if names else "")
        if names:
            self.record_device_combo.setCurrentIndex(0)

    def _refresh_input_devices(self, allow_install=False, interactive=False):
        if allow_install:
            try:
                self._ensure_packages(["sounddevice"], "Fonction micro")
            except Exception as exc:
                self._set_input_devices([])
                if interactive:
                    messagebox.showerror("Micro", str(exc))
                else:
                    self.status_text.set("Micro indisponible : dependance audio absente.")
                return
        elif not self._has_package("sounddevice"):
            self._append_diag_log("[MIC] sounddevice absent au demarrage, initialisation micro differee.")
            self._set_input_devices([])
            if interactive:
                messagebox.showinfo(
                    "Micro",
                    "Le module micro n'est pas encore disponible dans cet environnement.\n\n"
                    "Installe les dependances audio ou relance l'actualisation une fois l'environnement prepare."
                )
            else:
                self.status_text.set("Studio ouvert. Module micro non charge pour ce lancement.")
            return
        try:
            import sounddevice as sd
            self._set_input_devices(list_input_devices(sd))
            if interactive and not self.input_devices:
                messagebox.showinfo("Micro", "Aucun micro detecte actuellement.")
        except Exception as exc:
            self._set_input_devices([])
            if interactive:
                messagebox.showerror("Micro", f"Impossible de lire les micros disponibles.\n\n{exc}")
            else:
                self.status_text.set("Studio ouvert. Lecture des micros indisponible dans cet environnement.")

    def _start_recording(self):
        if self.is_recording:
            return
        if not self.record_device_var.get():
            self._refresh_input_devices(allow_install=True, interactive=True)
        if not self.record_device_var.get():
            messagebox.showinfo("Enregistrement", "Aucun micro detecte ou selectionne.")
            return
        try:
            self._ensure_packages(["sounddevice"], "Enregistrement micro")
            import sounddevice as sd
            device_index = int(self.record_device_var.get().split(" - ", 1)[0])
            self.record_chunks = []
            self.record_level_var.set(0.0)
            self.record_elapsed_var.set("00:00.0")
            self.record_status_var.set("Enregistrement en attente de voix...")
            callback = build_recording_callback(self.record_chunks, meter_cb=self._on_record_meter)
            self.record_stream = sd.InputStream(device=device_index, channels=1, samplerate=self.record_sr, dtype="float32", callback=callback)
            self.record_stream.start()
            self.is_recording = True
            self.record_started_at = time.time()
            self.record_btn.setEnabled(False)
            self.stop_record_btn.setEnabled(True)
            self.status_text.set("Enregistrement micro en cours...")
            self._open_recording_window()
            self._tick_recording_visual()
        except Exception as exc:
            messagebox.showerror("Enregistrement", str(exc))

    def _stop_recording(self):
        if not self.is_recording:
            return
        try:
            import numpy as np
            self.record_stream.stop()
            self.record_stream.close()
            self.record_stream = None
            self.is_recording = False
            self.record_started_at = None
            self.record_btn.setEnabled(True)
            self.stop_record_btn.setEnabled(False)
            self._close_recording_window()

            if not self.record_chunks:
                self.status_text.set("Aucun son capture.")
                return

            audio = np.concatenate(self.record_chunks, axis=0).astype("float32")
            peak = float(np.max(np.abs(audio))) if audio.size else 0.0
            if peak > 1e-6:
                audio = peak_normalize(audio.reshape(-1, 1), target_peak=0.98).reshape(-1)
            name = self.record_name_var.get().strip() or f"Prise {len(self.tracks) + 1}"
            self._append_track(name, "Enregistrement micro", "", audio.reshape(-1, 1), self.record_sr)
            self.status_text.set(f"Prise ajoutee comme nouvelle piste : {name}")
            self._set_active_track(len(self.tracks) - 1)
        except Exception as exc:
            messagebox.showerror("Enregistrement", str(exc))

    def _open_recording_window(self):
        if self._record_window is not None:
            self._record_window.raise_()
            self._record_window.activateWindow()
            return
        win = QDialog(self.window)
        win.setWindowTitle("Texte et prise voix")
        win.resize(560, 340)
        win.setWindowFlag(Qt.WindowStaysOnTopHint, True)

        v = QVBoxLayout(win)
        v.setContentsMargins(20, 14, 20, 14)
        title = QLabel("TEXTE ET ENREGISTREMENT")
        title.setStyleSheet(f"color:{PINK}; font-size:13px; font-weight:700; letter-spacing:1px;")
        title.setAlignment(Qt.AlignCenter)
        v.addWidget(title)
        status = QLabel()
        status.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px; font-weight:700;")
        status.setAlignment(Qt.AlignCenter)
        self._bind_label(status, self.record_status_var)
        v.addWidget(status)
        elapsed = QLabel()
        elapsed.setStyleSheet(f"color:{GOLD}; font-size:20px; font-weight:700; font-family:Consolas;")
        elapsed.setAlignment(Qt.AlignCenter)
        self._bind_label(elapsed, self.record_elapsed_var)
        v.addWidget(elapsed)

        level_bar = QProgressBar()
        level_bar.setRange(0, 100)
        self.record_level_var.subscribe(lambda val: level_bar.setValue(int(float(val))))
        v.addWidget(level_bar)

        lbl = QLabel("Texte a lire")
        lbl.setStyleSheet(f"color:{TEXT_SOFT}; font-size:10px; font-weight:700;")
        v.addWidget(lbl)
        toolbar = QHBoxLayout()
        open_btn = QPushButton("Ouvrir un texte")
        open_btn.setCursor(Qt.PointingHandCursor)
        open_btn.clicked.connect(self._load_recording_prompt_file)
        toolbar.addWidget(open_btn)
        toolbar.addStretch()
        v.addLayout(toolbar)

        prompt_box = QTextEdit()
        prompt_box.setPlainText(self.record_prompt_var.get())
        prompt_box.textChanged.connect(
            lambda: self.record_prompt_var.set(prompt_box.toPlainText()))
        v.addWidget(prompt_box, 1)

        self._record_window = win
        self._record_prompt_box = prompt_box
        win.show()
        self.status_text.set("Fenetre texte ouverte. Tu peux la deplacer et enregistrer ensuite.")

    def _load_recording_prompt_file(self):
        path = filedialog.askopenfilename(
            parent=self._record_window or self.window,
            title="Ouvrir un fichier texte",
            filetypes=[("Fichiers texte", "*.txt *.md *.rtf"), ("Tous les fichiers", "*.*")],
        )
        if not path:
            return
        try:
            text = Path(path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = Path(path).read_text(encoding="cp1252")
        except Exception as exc:
            messagebox.showerror("Texte", str(exc))
            return

        self.record_prompt_var.set(text)
        if self._record_prompt_box is not None:
            self._record_prompt_box.blockSignals(True)
            self._record_prompt_box.setPlainText(text)
            self._record_prompt_box.blockSignals(False)
        self.status_text.set(f"Texte charge : {os.path.basename(path)}")

    def _close_recording_window(self):
        if self._recording_job is not None:
            self.root.after_cancel(self._recording_job)
            self._recording_job = None
        if self._record_window is not None:
            try:
                self._record_window.close()
                self._record_window.deleteLater()
            except Exception:
                pass
            self._record_window = None
        self._record_prompt_box = None
        self.record_level_var.set(0.0)

    def _on_record_meter(self, indata):
        import numpy as np

        peak = float(np.max(np.abs(indata))) if indata is not None and len(indata) else 0.0
        meter = max(0.0, min(100.0, peak * 180.0))
        self.root.after(0, lambda meter=meter: self.record_level_var.set(meter))
        if peak > 0.02:
            self.root.after(0, lambda: self.record_status_var.set("Voix detectee : enregistrement en cours..."))

    def _tick_recording_visual(self):
        if not self.is_recording:
            return
        elapsed = 0.0 if self.record_started_at is None else max(0.0, time.time() - self.record_started_at)
        minutes = int(elapsed // 60)
        seconds = elapsed - minutes * 60
        self.record_elapsed_var.set(f"{minutes:02d}:{seconds:04.1f}")
        if self.record_level_var.get() < 1.0:
            self.record_status_var.set("Enregistrement en cours... parle dans le micro.")
        self._recording_job = self.root.after(120, self._tick_recording_visual)

    # ── Modificateur de voix ───────────────────────────────────────────────────
    def _apply_voice_preset(self):
        preset = self.voice_presets.get(self.voice_preset_var.get())
        if not preset:
            return
        self.pitch_var.set(preset["pitch"])
        self.presence_var.set(preset["presence"])
        self.warmth_var.set(preset["warmth"])
        self.reverb_var.set(preset["reverb"])
        self.status_text.set(f"Preset voix applique : {self.voice_preset_var.get()}")

    def _preview_voice_modifier(self):
        track = self._get_active_track()
        if track is None:
            messagebox.showinfo("Voix", "Selectionne d'abord une piste voix ou une prise micro.")
            return
        try:
            processed = process_voice_audio(
                track["audio"],
                track["sr"],
                float(self.pitch_var.get()),
                float(self.presence_var.get()),
                float(self.warmth_var.get()),
                float(self.reverb_var.get()),
            )
            self._play_array(processed, track["sr"], f"Ecoute de la voix modifiee : {track['name']}...")
        except Exception as exc:
            messagebox.showerror("Voix", str(exc))

    def _render_voice_modifier(self):
        track = self._get_active_track()
        if track is None:
            messagebox.showinfo("Voix", "Selectionne d'abord une piste a transformer.")
            return
        try:
            processed = process_voice_audio(
                track["audio"],
                track["sr"],
                float(self.pitch_var.get()),
                float(self.presence_var.get()),
                float(self.warmth_var.get()),
                float(self.reverb_var.get()),
            )
            out_name = self.voice_name_var.get().strip() or f"{track['name']}_modifiee"
            display = f"Voix modifiee ({self.voice_preset_var.get()})"
            self._append_track(out_name, display, "", processed, track["sr"])
            self.status_text.set(f"Nouvelle piste creee depuis {track['name']} avec le preset {self.voice_preset_var.get()}.")
            self._set_active_track(len(self.tracks) - 1)
        except Exception as exc:
            messagebox.showerror("Voix", str(exc))

    # ── Analyse IA ─────────────────────────────────────────────────────────────
    def _start_analysis(self):
        if self.analysis_running:
            return
        track = self._get_active_track()
        if track is None:
            messagebox.showinfo("Analyse IA", "Selectionne d'abord une piste ou charge un mix.")
            return
        if not track["path"]:
            messagebox.showinfo("Analyse IA", "L'analyse IA a besoin d'un fichier disque.")
            return
        self.analysis_running = True
        voice_mode = self.analysis_voice_mode_var.get().strip()
        forced_voice_count = None if voice_mode == "Auto" else int(voice_mode)
        self.analysis_progress.set(0)
        self.analysis_status_text.set(f"Preparation de {track['name']}...")
        self.analysis_btn.setText("Analyse en cours...")
        self.analysis_btn.setEnabled(False)
        if self.header_logo is not None:
            self.header_logo.set_loading(True)
        self._analysis_anim_job = None
        self._start_progress_animation()
        self._open_progress_window(track["name"])
        threading.Thread(target=self._run_analysis, args=(track, forced_voice_count), daemon=True).start()

    def _open_progress_window(self, track_name):
        """Ouvre une fenetre flottante de progression pendant l'analyse IA."""
        win = _ProgressDialog(self.window, self)
        win.setWindowTitle("Analyse IA en cours...")
        win.setFixedSize(520, 230)
        win.setWindowFlag(Qt.WindowStaysOnTopHint, True)

        v = QVBoxLayout(win)
        v.setContentsMargins(24, 16, 24, 14)
        v.setSpacing(8)
        logo_row = QHBoxLayout()
        logo_row.setAlignment(Qt.AlignCenter)
        logo_row.addWidget(AngelusLogoWidget(size=56, loading=True))
        v.addLayout(logo_row)
        title = QLabel("ANALYSE IA EN COURS")
        title.setStyleSheet(f"color:{GOLD}; font-size:13px; font-weight:700; letter-spacing:1px;")
        title.setAlignment(Qt.AlignCenter)
        v.addWidget(title)
        tr = QLabel(f"Piste : {track_name}")
        tr.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        tr.setAlignment(Qt.AlignCenter)
        v.addWidget(tr)

        bar = QProgressBar()
        bar.setRange(0, 100)
        self.analysis_progress.subscribe(lambda val: bar.setValue(int(float(val))))
        v.addWidget(bar)

        status = QLabel()
        status.setStyleSheet(f"color:{GOLD}; font-size:11px; font-weight:700;")
        status.setWordWrap(True)
        status.setAlignment(Qt.AlignCenter)
        self._bind_label(status, self.analysis_status_text)
        v.addWidget(status)

        self._progress_window = win
        win.show()

    def _close_progress_window(self):
        """Ferme la fenetre flottante de progression."""
        win = self._progress_window
        if win is not None:
            try:
                win.close()
                win.deleteLater()
            except Exception:
                pass
            self._progress_window = None

    def _start_progress_animation(self):
        """Anime la barre de progression tant que l'analyse tourne."""
        messages = [
            (5,  "Preparation audio en cours..."),
            (18, "Verification des composants IA..."),
            (35, "Separation musique / voix en cours — patience..."),
            (55, "Isolation des pistes vocales..."),
            (72, "Detection du genre vocal (homme / femme)..."),
            (85, "Nettoyage des stems..."),
            (94, "Finalisation des pistes de travail..."),
        ]
        self._anim_messages = messages
        self._anim_step = 0
        self._tick_progress_animation()

    def _tick_progress_animation(self):
        if not self.analysis_running:
            return
        messages = self._anim_messages
        step = self._anim_step
        current = self.analysis_progress.get()
        if step < len(messages):
            target_pct, label = messages[step]
            if current >= target_pct - 1:
                self.analysis_status_text.set(label)
                self._anim_step += 1
            else:
                increment = max(0.3, (target_pct - current) * 0.04)
                self.analysis_progress.set(min(current + increment, 97.0))
        else:
            if current < 97.0:
                self.analysis_progress.set(min(current + 0.1, 97.0))
        self._analysis_anim_job = self.root.after(180, self._tick_progress_animation)

    def _run_analysis(self, track, forced_voice_count=None):
        success_result = None
        error_exc = None
        try:
            self.root.after(0, lambda: self.status_text.set(f"Analyse IA en cours sur {track['name']}..."))
            self.root.after(0, lambda: self.analysis_status_text.set(f"Analyse audio en cours : separation de {track['name']}..."))
            result = self.separation_pipeline.analyze_file(
                track["path"],
                progress_cb=lambda p: self.root.after(0, lambda p=p: self._update_analysis_progress(p, track["name"])),
                forced_voice_count=forced_voice_count,
            )
            success_result = result
        except Exception as exc:
            error_exc = exc
        finally:
            # Tout passe par root.after pour rester dans le thread interface
            self.root.after(0, lambda: self._finish_analysis(track, success_result, error_exc))

    def _finish_analysis(self, track, result, error_exc):
        """Appelee dans le thread interface apres la fin de l'analyse."""
        job = getattr(self, '_analysis_anim_job', None)
        if job is not None:
            self.root.after_cancel(job)
            self._analysis_anim_job = None
        self.analysis_running = False
        if self.header_logo is not None:
            self.header_logo.set_loading(False)

        self.analysis_btn.setText("Analyser le mix actif")
        self.analysis_btn.setEnabled(True)

        if error_exc is not None:
            self._close_progress_window()
            messagebox.showerror("Analyse IA", str(error_exc))
            self.debug_text.set(f"Diagnostic IA :\nConsulte le log ici :\n{DIAG_LOG_PATH}")
            self.status_text.set("Erreur IA : separation indisponible actuellement. Consulte le log diagnostic.")
            self.analysis_status_text.set("Analyse audio interrompue. Consulte le diagnostic.")
            self.analysis_progress.set(0)
        else:
            self.analysis_progress.set(100)
            self.analysis_status_text.set("Chargement final des pistes de travail...")
            self.status_text.set("Analyse IA terminee. Finalisation et ajout des pistes dans le studio...")
            self._append_analysis_result(track["name"], result)
            self.analysis_status_text.set("Analyse audio terminee. Les pistes de travail sont pretes.")
            self.status_text.set("Analyse IA terminee. Les sous-pistes detectees ont ete ajoutees au studio.")
            self._close_progress_window()

    def _update_analysis_progress(self, progress_value, track_name):
        value = max(0.0, min(100.0, float(progress_value)))
        self.analysis_progress.set(value)
        if value < 15:
            detail = "Preparation audio..."
        elif value < 35:
            detail = "Telechargement / verification des composants..."
        elif value < 60:
            detail = "Separation du mix en cours..."
        elif value < 85:
            detail = "Nettoyage et extraction des pistes..."
        elif value < 100:
            detail = "Finalisation des pistes de travail..."
        else:
            detail = "Analyse audio terminee."
        self.analysis_status_text.set(f"{detail} {value:.0f}% - {track_name}")

    def _append_analysis_result(self, base_name, result):
        self._stop_audio()
        prefix = f"{base_name}_"
        created = []
        new_tracks = []
        for stem in result.stems:
            stem_name = stem.name.replace("Piste ", "")
            new_name = f"{base_name}_{stem_name.replace(' ', '_').lower()}"
            stem_audio = stem.audio
            name_lower = new_name.lower()
            display_source = stem.display_source
            if "voix" in name_lower or "vocal" in name_lower:
                display_source = detect_voice_gender(stem_audio, stem.sr)
            preview = self._build_preview_peaks(stem_audio.mean(axis=1))
            new_tracks.append(build_track_entry(new_name, display_source, stem.path, stem_audio, stem.sr, preview))
            created.append(stem.name)
        self._diag_log(
            "[ANALYSIS] append_result "
            f"base={base_name} source={getattr(result, 'source_path', '')} "
            f"created={created} detected_speakers={result.debug.get('detected_speakers', 0)}"
        )
        if new_tracks:
            to_remove = set()
            import os as _os
            src_stem = ""
            if getattr(result, 'source_path', None):
                src_stem = _os.path.splitext(_os.path.basename(result.source_path))[0]
            for idx, track in enumerate(self.tracks):
                tname = track.get("name", "")
                tpath = track.get("path", "")
                if tname.startswith(prefix):
                    to_remove.add(idx)
                elif getattr(result, 'source_path', None) and tpath == result.source_path:
                    to_remove.add(idx)
                elif tname == base_name:
                    to_remove.add(idx)
                elif tname == base_name.rsplit(".", 1)[0]:
                    to_remove.add(idx)
                elif src_stem and tname == src_stem:
                    to_remove.add(idx)
            self._diag_log(
                "[ANALYSIS] remove_source "
                f"prefix={prefix} src_stem={src_stem} "
                f"remove={[self.tracks[idx].get('name', '') for idx in sorted(to_remove)]}"
            )
            for idx in sorted(to_remove, reverse=True):
                self._remove_track(idx)
            self.tracks.extend(new_tracks)
            self.session_text.set(f"{len(self.tracks)} piste(s) chargee(s)")
            self._rebuild_lanes()
            self._refresh_track_summary()
            self._draw_ruler()
        self.debug_text.set(build_debug_text(result.debug))
        detected_speakers = result.debug.get("detected_speakers", 0)
        created_label = ", ".join(created) if created else "aucune piste exploitable"
        self.status_text.set(
            f"Analyse IA terminee : {created_label}. Speakers estimes : {detected_speakers}."
        )
        if self.tracks:
            source_indexes = [i for i, t in enumerate(self.tracks) if t["name"].startswith(prefix)]
            if source_indexes:
                self._set_active_track(source_indexes[0])
        self.lane_scroll_area.verticalScrollBar().setValue(0)

    # ── Divers ─────────────────────────────────────────────────────────────────
    def _open_folder(self, path):
        open_folder(path)

    def _build_preview_peaks(self, mono):
        return build_preview_peaks(mono)

    def _append_track(self, name, display_source, path, audio, sr):
        preview = self._build_preview_peaks(audio.mean(axis=1))
        self.session.append_track(name, display_source, path, audio, sr, preview)
        self.session_text.set(f"{len(self.tracks)} piste(s) chargee(s)")
        self._rebuild_lanes()
        self._refresh_track_summary()
        self._draw_ruler()

    def _resample_preview(self, peaks, width):
        return resample_preview(peaks, width)

    def _fmt_time(self, value):
        total_ms = int(round(value * 1000))
        minutes = total_ms // 60000
        seconds = (total_ms % 60000) // 1000
        millis = total_ms % 1000
        return f"{minutes:02d}:{seconds:02d}.{millis:03d}"

    def _on_close(self):
        try:
            if self.record_stream is not None:
                self.record_stream.stop()
                self.record_stream.close()
        except Exception:
            pass
        try:
            import sounddevice as sd
            stop_playback(sd)
        except Exception:
            pass
        if self.playback_job is not None:
            self.root.after_cancel(self.playback_job)


if __name__ == "__main__":
    AngelusAudioApp()
