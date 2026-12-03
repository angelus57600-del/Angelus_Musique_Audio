"""Widgets PySide6 du studio : pistes (lanes) et segments."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class WaveformWidget(QWidget):
    """Zone de dessin de la forme d'onde d'une piste."""

    pressed = Signal(int, int)    # x, width
    dragged = Signal(int, int)
    released = Signal(int, int)

    def __init__(self, lane, parent=None):
        super().__init__(parent)
        self.lane = lane
        self.setMinimumHeight(lane.theme["LANE_HEIGHT"])
        self.setMaximumHeight(lane.theme["LANE_HEIGHT"])
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.CrossCursor)
        self.setMouseTracking(False)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.pressed.emit(int(event.position().x()), self.width())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self.dragged.emit(int(event.position().x()), self.width())

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.released.emit(int(event.position().x()), self.width())

    def paintEvent(self, _event):
        lane = self.lane
        t = lane.theme
        app = lane.app
        track = lane.track
        width = self.width()
        height = self.height()

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)
        p.fillRect(0, 0, width, height, QColor(t["BG_ACCENT"]))
        if width < 8 or height < 8:
            p.end()
            return

        active = app.active_track_index == lane.index
        muted = bool(track.get("muted", False))
        color = QColor(t["GOLD"] if active else t["TEAL"])
        if muted:
            color = QColor(t["TEXT_SOFT"])

        if lane._cached_width != width:
            lane._cached_peaks = app._resample_preview(track["preview_peaks"], width)
            lane._cached_width = width
        peaks = lane._cached_peaks
        mid = height // 2

        # Bande d'accent à gauche
        p.fillRect(0, 0, max(4, int(width * 0.006)), height, color)

        usable_width = app._lane_usable_width(width, track["duration_sec"])
        # Ligne centrale subtile
        p.setPen(QPen(QColor(t["LINE"]), 1))
        p.drawLine(0, mid, width, mid)

        # Forme d'onde avec léger dégradé de transparence sur les bords
        wave_color = QColor(color)
        wave_color.setAlpha(215 if not muted else 115)
        pen = QPen(wave_color)
        pen.setWidth(1)
        p.setPen(pen)
        for x, value in enumerate(peaks[:usable_width]):
            bar_h = max(1, int(value * (mid - 6)))
            p.drawLine(x, mid - bar_h, x, mid + bar_h)

        if width > usable_width:
            p.fillRect(usable_width, 0, width - usable_width, height, QColor("#0d1117"))

        sel = app.selection
        if sel and sel["track_index"] == lane.index:
            x1 = app._sample_to_x(sel["start_sample"], width, track["total_samples"], track["duration_sec"])
            x2 = app._sample_to_x(sel["end_sample"], width, track["total_samples"], track["duration_sec"])
            left = min(x1, x2)
            right = max(x1, x2)
            overlay = QColor(t["GOLD"])
            overlay.setAlpha(60)
            p.fillRect(left, 0, max(1, right - left), height, overlay)
            p.setPen(QPen(QColor(t["GOLD"]), 2))
            p.drawRect(left, 1, max(1, right - left), height - 2)

        if active:
            p.setPen(QPen(QColor(t["GOLD"]), 2))
            p.drawRect(1, 1, width - 3, height - 3)

        playhead_sec = app._current_playhead_sec()
        if (
            playhead_sec is not None
            and app.playback_track_index == lane.index
            and track["duration_sec"] > 0
        ):
            x = app._sample_to_x(
                int(playhead_sec * track["sr"]),
                width,
                track["total_samples"],
                track["duration_sec"],
            )
            p.setPen(QPen(QColor(t["RED"]), 2))
            p.drawLine(x, 0, x, height)
            p.fillRect(max(0, x - 3), 0, 6, 8, QColor(t["RED"]))
        p.end()


def _small_btn(text, theme, danger=False):
    b = QPushButton(text)
    b.setCursor(Qt.PointingHandCursor)
    color = theme["TEXT_DIM"]
    b.setStyleSheet(
        f"QPushButton {{ background:{theme['BTN_GRAY']}; color:{color};"
        "  border:none; border-radius:5px; padding:3px 6px;"
        "  font-size:10px; font-weight:600; }"
        f"QPushButton:hover {{ background:{theme['RED'] if danger else theme['GOLD']};"
        f"  color:{theme['BG_ROOT']}; }}"
    )
    return b


class TrackLane:
    """Une piste visible dans la zone studio (version PySide6)."""

    def __init__(self, parent_layout, track, index, app, theme):
        self.track = track
        self.index = index
        self.app = app
        self.theme = theme
        self.wave = None
        self._cached_width = None
        self._cached_peaks = []

        self.frame = QFrame()
        self.frame.setObjectName("laneFrame")
        self.frame.setStyleSheet(
            f"QFrame#laneFrame {{ background:{theme['BG_CARD_ALT']}; border:1px solid {theme['LINE']}; border-radius:8px; }}"
            f"QFrame#laneFrame:hover {{ border-color:#3a4456; }}"
        )
        self.frame.setFixedHeight(theme["LANE_HEIGHT"] + 8)
        self._build()
        parent_layout.addWidget(self.frame)

    def _build(self):
        t = self.theme
        row = QHBoxLayout(self.frame)
        row.setContentsMargins(0, 2, 8, 2)
        row.setSpacing(0)

        left = QWidget()
        left.setFixedWidth(t["LANE_CTRL_WIDTH"])
        lv = QVBoxLayout(left)
        lv.setContentsMargins(10, 6, 8, 6)
        lv.setSpacing(2)

        name_lbl = QLabel(self.track["name"])
        name_lbl.setStyleSheet(f"color:{t['TEXT']}; font-size:12px; font-weight:700; background:transparent;")
        lv.addWidget(name_lbl)

        meta_row = QHBoxLayout()
        display_source = self.track["display_source"]
        meta_color = t["TEXT_DIM"]
        if "Voix" in display_source:
            meta_color = t["TEAL"]
        if "Musique" in display_source or "instrumental" in display_source:
            meta_color = t["GOLD"]
        src_lbl = QLabel(display_source)
        src_lbl.setStyleSheet(f"color:{meta_color}; font-size:9px; font-family:Consolas; background:transparent;")
        dur_lbl = QLabel(self.app._fmt_time(self.track["duration_sec"]))
        dur_lbl.setStyleSheet(f"color:{t['GOLD']}; font-size:9px; font-weight:700; background:transparent;")
        meta_row.addWidget(src_lbl)
        meta_row.addStretch()
        meta_row.addWidget(dur_lbl)
        lv.addLayout(meta_row)

        action_row = QHBoxLayout()
        action_row.setSpacing(3)
        self._mute_btn = _small_btn("Muet", t, danger=True)
        self._mute_btn.clicked.connect(self._on_mute_toggle)
        action_row.addWidget(self._mute_btn)

        for label, tip, cb, danger in (
            ("Edit", "Selectionner cette piste comme piste active", lambda: self.app._set_active_track(self.index), False),
            ("Solo", "Ecouter uniquement cette piste", lambda: self.app._play_track(self.index), False),
            ("Nom", "Renommer cette piste", lambda: self.app._rename_track(self.index), False),
            ("Exp", "Exporter cette piste en WAV", lambda: self.app._export_track(self.index), False),
            ("X", "Retirer cette piste du studio", lambda: self.app._remove_track(self.index), True),
        ):
            b = _small_btn(label, t, danger=danger)
            b.setToolTip(tip)
            b.clicked.connect(cb)
            action_row.addWidget(b)
        action_row.addStretch()
        lv.addLayout(action_row)
        row.addWidget(left)

        self.wave = WaveformWidget(self)
        self.wave.pressed.connect(lambda x, w: self.app._on_lane_press(self.index, x, w))
        self.wave.dragged.connect(lambda x, w: self.app._on_lane_drag(self.index, x, w))
        self.wave.released.connect(lambda x, w: self.app._on_lane_release(self.index, x, w))
        row.addWidget(self.wave, 1)

        self.refresh_mute_btn()

    def redraw(self):
        if self.wave is not None:
            self.wave.update()

    def _on_mute_toggle(self):
        muted = not bool(self.track.get("muted", False))
        self.track["muted"] = muted
        self.refresh_mute_btn()
        self.app._toggle_track_mute(self.index, muted)

    def refresh_mute_btn(self):
        t = self.theme
        muted = bool(self.track.get("muted", False))
        self._mute_btn.setText("● Muet" if muted else "Muet")
        if muted:
            self._mute_btn.setStyleSheet(
                f"QPushButton {{ background:{t['RED']}; color:{t['BG_CARD_ALT']};"
                "  border:none; border-radius:5px; padding:3px 6px;"
                "  font-size:10px; font-weight:700; }"
            )
        else:
            self._mute_btn.setStyleSheet(
                f"QPushButton {{ background:{t['BTN_GRAY']}; color:{t['TEXT_DIM']};"
                "  border:none; border-radius:5px; padding:3px 6px;"
                "  font-size:10px; font-weight:600; }"
                f"QPushButton:hover {{ background:{t['RED']}; color:{t['BG_CARD_ALT']}; }}"
            )

    def destroy(self):
        self.frame.setParent(None)
        self.frame.deleteLater()


class SegmentRow:
    """Ligne segment (version PySide6)."""

    def __init__(self, parent_layout, segment, app, theme):
        self.segment = segment
        self.app = app
        self.theme = theme

        self.frame = QFrame()
        self.frame.setStyleSheet(
            f"QFrame {{ background:{theme['BG_CARD_ALT']}; border-radius:8px; }}"
        )
        self._build()
        parent_layout.addWidget(self.frame)

    @property
    def keep_var(self):
        return self._keep_var

    def _build(self):
        t = self.theme
        row = QHBoxLayout(self.frame)
        row.setContentsMargins(12, 10, 12, 10)

        left = QVBoxLayout()
        self._keep_check = QCheckBox("Conserver")
        self._keep_check.setChecked(True)
        self._keep_check.setStyleSheet(f"color:{t['TEAL']}; font-weight:700; background:transparent;")
        self._keep_check.stateChanged.connect(lambda _s: self.app._refresh_segment_summary())

        class _KeepVar:
            def __init__(self, cb):
                self._cb = cb

            def get(self):
                return self._cb.isChecked()

            def set(self, v):
                self._cb.setChecked(bool(v))

        self._keep_var = _KeepVar(self._keep_check)
        left.addWidget(self._keep_check)

        name = QLabel(self.segment["name"])
        name.setStyleSheet(f"color:{t['TEXT']}; font-size:14px; font-weight:700; background:transparent;")
        left.addWidget(name)
        tr = QLabel(self.segment["track_name"])
        tr.setStyleSheet(f"color:{t['GOLD']}; font-size:11px; font-weight:700; background:transparent;")
        left.addWidget(tr)
        times = QLabel(
            f"Debut {self.app._fmt_time(self.segment['start_sec'])}  |  "
            f"Fin {self.app._fmt_time(self.segment['end_sec'])}  |  "
            f"Duree {self.app._fmt_time(self.segment['duration_sec'])}"
        )
        times.setStyleSheet(f"color:{t['TEXT_DIM']}; font-size:11px; font-family:Consolas; background:transparent;")
        left.addWidget(times)
        row.addLayout(left, 1)

        right = QHBoxLayout()
        right.setSpacing(6)
        for label, cb in (
            ("Ecouter", lambda: self.app._play_segment(self.segment)),
            ("Revoir", lambda: self.app._focus_segment(self.segment)),
            ("Exporter", lambda: self.app._export_single_segment(self.segment)),
        ):
            b = _small_btn(label, t)
            b.clicked.connect(cb)
            right.addWidget(b)
        row.addLayout(right)

    def destroy(self):
        self.frame.setParent(None)
        self.frame.deleteLater()
     