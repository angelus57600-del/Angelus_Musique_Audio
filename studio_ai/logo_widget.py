"""Logo vectoriel anime et ecran de chargement (splash) pour Angelus Musique Audio."""
from __future__ import annotations

import math
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QBrush,
    QColor,
    QConicalGradient,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)


def _draw_angelus_emblem(
    painter: QPainter,
    cx: float,
    cy: float,
    radius: float,
    phase: float,
    loading: bool = False,
    active: bool = False,
) -> None:
    """Dessine le logo Angelus (halo, ailes stylisees et spectre audio central)."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)

    # Halo radial subtil en arriere-plan
    glow = QRadialGradient(cx, cy, radius * 1.15)
    glow_alpha = 70 if (loading or active) else 38
    glow.setColorAt(0.0, QColor(122, 162, 247, glow_alpha))
    glow.setColorAt(0.55, QColor(86, 160, 142, int(glow_alpha * 0.55)))
    glow.setColorAt(1.0, QColor(16, 19, 23, 0))
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(glow))
    painter.drawEllipse(QRectF(cx - radius * 1.15, cy - radius * 1.15, radius * 2.3, radius * 2.3))

    # Disque sombre central
    disc_r = radius * 0.86
    disc_grad = QLinearGradient(cx - disc_r, cy - disc_r, cx + disc_r, cy + disc_r)
    disc_grad.setColorAt(0.0, QColor("#18202c"))
    disc_grad.setColorAt(1.0, QColor("#0d1117"))
    painter.setBrush(QBrush(disc_grad))
    painter.setPen(QPen(QColor("#2c3748"), max(1.2, radius * 0.03)))
    painter.drawEllipse(QRectF(cx - disc_r, cy - disc_r, disc_r * 2, disc_r * 2))

    # Anneau lumineux rotatif (plus rapide et vif en mode chargement)
    ring_r = radius * 0.92
    ring_rect = QRectF(cx - ring_r, cy - ring_r, ring_r * 2, ring_r * 2)
    if loading or active:
        conical = QConicalGradient(cx, cy, -math.degrees(phase) * 2.2)
        conical.setColorAt(0.0, QColor("#7aa2f7"))
        conical.setColorAt(0.35, QColor("#56a08e"))
        conical.setColorAt(0.65, QColor(122, 162, 247, 30))
        conical.setColorAt(1.0, QColor("#7aa2f7"))
        pen = QPen(QBrush(conical), max(2.2, radius * 0.065), Qt.SolidLine, Qt.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(ring_rect)
    else:
        ring_grad = QLinearGradient(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r)
        ring_grad.setColorAt(0.0, QColor("#7aa2f7"))
        ring_grad.setColorAt(0.5, QColor("#56a08e"))
        ring_grad.setColorAt(1.0, QColor("#b48ead"))
        painter.setPen(QPen(QBrush(ring_grad), max(1.8, radius * 0.05)))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(ring_rect)

    # Ailes stylisees (gauche et droite)
    wing_grad = QLinearGradient(cx - disc_r, cy, cx + disc_r, cy)
    wing_grad.setColorAt(0.0, QColor("#7aa2f7"))
    wing_grad.setColorAt(0.5, QColor("#a9c5ff"))
    wing_grad.setColorAt(1.0, QColor("#56a08e"))
    painter.setPen(Qt.NoPen)
    painter.setBrush(QBrush(wing_grad))

    pulse = 1.0 + (0.04 * math.sin(phase * 2.0) if (loading or active) else 0.0)
    for sign in (-1.0, 1.0):
        for idx, (y_off, span, thick) in enumerate(((-0.22, 0.56, 0.095), (-0.03, 0.48, 0.085), (0.16, 0.36, 0.075))):
            path = QPainterPath()
            sx = cx + sign * radius * 0.24
            sy = cy + radius * y_off
            ex = cx + sign * radius * (0.24 + span * pulse)
            ey = sy - radius * (0.14 - idx * 0.03)
            ctrl_x = cx + sign * radius * (0.24 + span * 0.58)
            ctrl_y = sy - radius * 0.19
            path.moveTo(sx, sy)
            path.quadTo(ctrl_x, ctrl_y, ex, ey)
            path.quadTo(ctrl_x, ctrl_y + radius * thick, sx, sy + radius * thick * 0.85)
            path.closeSubpath()
            painter.drawPath(path)

    # Barres de spectre audio au centre (animees quand loading/active)
    bar_heights = [0.28, 0.52, 0.72, 0.52, 0.28]
    bar_count = len(bar_heights)
    bar_w = max(2.0, radius * 0.075)
    gap = bar_w * 0.65
    total_w = bar_count * bar_w + (bar_count - 1) * gap
    start_x = cx - total_w / 2.0

    for i, base_h in enumerate(bar_heights):
        if loading or active:
            wave = 0.55 + 0.45 * math.sin(phase * 3.4 + i * 0.95)
            h_ratio = max(0.18, base_h * wave)
        else:
            h_ratio = base_h * 0.82
        bh = radius * h_ratio * 0.85
        bx = start_x + i * (bar_w + gap)
        by = cy - bh / 2.0
        bar_color = QColor("#e7eaf0") if i == 2 else (QColor("#7aa2f7") if i % 2 == 1 else QColor("#56a08e"))
        painter.setBrush(bar_color)
        painter.drawRoundedRect(QRectF(bx, by, bar_w, bh), bar_w / 2.0, bar_w / 2.0)

    painter.restore()


def render_logo_pixmap(size: int = 256) -> QPixmap:
    """Genere un QPixmap haute resolution du logo Angelus."""
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    _draw_angelus_emblem(painter, size / 2.0, size / 2.0, size * 0.42, phase=0.0, loading=False, active=False)
    painter.end()
    return pm


def ensure_logo_file(path: str, size: int = 256) -> bool:
    """Cree logo.png s'il n'existe pas encore et retourne True si disponible."""
    try:
        pm = render_logo_pixmap(size)
        return pm.save(path, "PNG")
    except Exception:
        return False


class AngelusLogoWidget(QWidget):
    """Widget logo vectoriel anime (idle doux, ou rotation/egaliseur en chargement/lecture)."""

    def __init__(self, size: int = 68, loading: bool = False, parent=None):
        super().__init__(parent)
        self._size = size
        self._phase = 0.0
        self._loading = loading
        self._active = False
        self.setFixedSize(size, size)

        self._timer = QTimer(self)
        self._timer.setInterval(33)  # ~30 fps fluide et leger
        self._timer.timeout.connect(self._tick)
        if loading:
            self._timer.start()

    def set_loading(self, loading: bool) -> None:
        self._loading = bool(loading)
        self._sync_timer()
        self.update()

    def set_active(self, active: bool) -> None:
        self._active = bool(active)
        self._sync_timer()
        self.update()

    def _sync_timer(self) -> None:
        if self._loading or self._active:
            if not self._timer.isActive():
                self._timer.start()
        else:
            if self._timer.isActive():
                self._timer.stop()

    def _tick(self) -> None:
        step = 0.14 if self._loading else 0.09
        self._phase = (self._phase + step) % (math.tau * 10.0)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        _draw_angelus_emblem(
            painter,
            self.width() / 2.0,
            self.height() / 2.0,
            min(self.width(), self.height()) * 0.44,
            phase=self._phase,
            loading=self._loading,
            active=self._active,
        )
        painter.end()


class AngelusSplashScreen(QWidget):
    """Ecran de demarrage avec logo anime et barre de progression."""

    finished = Signal()

    def __init__(self, steps: list[tuple[int, str]] | None = None):
        super().__init__(None, Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(460, 310)

        self._steps = steps or [
            (18, "Initialisation du moteur audio..."),
            (45, "Verification des modules PySide6 & DSP..."),
            (72, "Detection des peripheriques d'entree..."),
            (92, "Preparation du studio multipiste..."),
            (100, "Pret !"),
        ]
        self._step_idx = 0
        self._fade_anim = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 16)

        card = QFrame()
        card.setObjectName("splashCard")
        card.setStyleSheet(
            "QFrame#splashCard {"
            "  background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #141922, stop:1 #0d1117);"
            "  border: 1px solid #2b3545;"
            "  border-radius: 18px;"
            "}"
        )
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 160))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(28, 24, 28, 22)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignCenter)

        logo_row = QHBoxLayout()
        logo_row.setAlignment(Qt.AlignCenter)
        self.logo = AngelusLogoWidget(size=104, loading=True)
        logo_row.addWidget(self.logo)
        layout.addLayout(logo_row)

        title = QLabel("ANGELUS")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            "color: #e7eaf0; font-size: 24px; font-weight: 800; letter-spacing: 4px; background: transparent;"
        )
        layout.addWidget(title)

        sub = QLabel("MUSIQUE · AUDIO STUDIO")
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet(
            "color: #7aa2f7; font-size: 11px; font-weight: 700; letter-spacing: 2px; background: transparent;"
        )
        layout.addWidget(sub)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFixedHeight(8)
        self.progress.setTextVisible(False)
        self.progress.setStyleSheet(
            "QProgressBar { background: #1e232b; border: none; border-radius: 4px; }"
            "QProgressBar::chunk {"
            "  background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7aa2f7, stop:1 #56a08e);"
            "  border-radius: 4px;"
            "}"
        )
        layout.addWidget(self.progress)

        self.status_label = QLabel("Demarrage...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #a0a7b4; font-size: 11px; background: transparent;")
        layout.addWidget(self.status_label)

        outer.addWidget(card)

    def start(self, interval_ms: int = 210) -> None:
        self._step_idx = 0
        self.show()
        self._advance()
        self._step_timer = QTimer(self)
        self._step_timer.setInterval(interval_ms)
        self._step_timer.timeout.connect(self._advance)
        self._step_timer.start()

    def _advance(self) -> None:
        if self._step_idx < len(self._steps):
            pct, msg = self._steps[self._step_idx]
            self.progress.setValue(pct)
            self.status_label.setText(msg)
            self._step_idx += 1
        else:
            self._step_timer.stop()
            self._fade_out()

    def _fade_out(self) -> None:
        self._fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self._fade_anim.setDuration(240)
        self._fade_anim.setStartValue(1.0)
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._fade_anim.finished.connect(self._on_faded)
        self._fade_anim.start()

    def _on_faded(self) -> None:
        self.logo.set_loading(False)
        self.close()
        self.finished.emit()
