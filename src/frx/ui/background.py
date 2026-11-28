from __future__ import annotations

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap, QResizeEvent
from PySide6.QtWidgets import QWidget

from ..constants import BACKGROUND_DIR


class BackgroundWidget(QWidget):
    """Full-window LSPDFR photo background with a slow horizontal pan."""

    # Cross the full 16:9 image in 15s. The last 1.5s crossfades to the next
    # photo while both keep panning, so the motion never stops.
    _FRAME_MS = 33
    _PAN_MS = 15000.0
    _FADE_MS = 1500.0
    _PAN_STEP = _FRAME_MS / _PAN_MS
    _FADE_STEP = (_FRAME_MS / 1000.0) / (_FADE_MS / 1000.0)
    _FADE_PAN = _FADE_MS / _PAN_MS

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._pixmaps: list[QPixmap] = []
        if BACKGROUND_DIR.is_dir():
            for path in sorted(BACKGROUND_DIR.glob("*")):
                if path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".webp"}:
                    continue
                pixmap = QPixmap(str(path))
                if not pixmap.isNull():
                    self._pixmaps.append(pixmap)

        self._scaled: list[QPixmap] = []
        self._current = 0
        self._next = 1 if len(self._pixmaps) > 1 else 0
        self._pan = 0.0
        self._next_pan = 0.0
        self._fade = 0.0
        self._fading = False

        self._timer = QTimer(self)
        self._timer.setInterval(self._FRAME_MS)
        self._timer.timeout.connect(self._tick)
        if self._pixmaps:
            self._timer.start()

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._rebuild_scaled()

    def _rebuild_scaled(self) -> None:
        if not self._pixmaps or self.width() <= 0 or self.height() <= 0:
            self._scaled = []
            return
        self._scaled = [
            pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            for pixmap in self._pixmaps
        ]

    def _tick(self) -> None:
        if not self._scaled:
            return

        self._pan = min(1.0, self._pan + self._PAN_STEP)
        if self._fading:
            self._fade = min(1.0, self._fade + self._FADE_STEP)
            self._next_pan = min(1.0, self._next_pan + self._PAN_STEP)
            if self._fade >= 1.0:
                self._current = self._next
                self._pan = self._next_pan
                self._next = (self._current + 1) % len(self._scaled)
                self._next_pan = 0.0
                self._fade = 0.0
                self._fading = False
        elif self._pan >= 1.0 - self._FADE_PAN and len(self._scaled) > 1:
            self._next = (self._current + 1) % len(self._scaled)
            self._next_pan = 0.0
            self._fade = 0.0
            self._fading = True
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if not self._scaled:
            painter.fillRect(self.rect(), QColor("#EEF3F8"))
            return

        self._draw(painter, self._scaled[self._current], self._pan, 1.0)
        if self._fading and self._next != self._current:
            self._draw(
                painter,
                self._scaled[self._next],
                self._next_pan,
                self._fade,
            )

    @staticmethod
    def _x_offset(pan: float, image_width: int, viewport_width: int) -> int:
        overflow = image_width - viewport_width
        if overflow > 0:
            pan = max(0.0, min(1.0, pan))
            return -round(overflow * pan)
        return (viewport_width - image_width) // 2

    def _draw(
        self,
        painter: QPainter,
        pixmap: QPixmap,
        pan: float,
        opacity: float,
    ) -> None:
        painter.setOpacity(opacity)
        rect = self.rect()
        x = self._x_offset(pan, pixmap.width(), rect.width())
        y = (rect.height() - pixmap.height()) // 2
        painter.drawPixmap(x, y, pixmap)


class StepDots(QWidget):
    """Small two-step progress indicator at the bottom of the window."""

    def __init__(self, count: int = 2, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._count = count
        self._current = 0
        self.setFixedSize(max(32, count * 16), 18)

    def set_current(self, index: int) -> None:
        self._current = max(0, min(index, self._count - 1))
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        y = self.height() / 2
        for index in range(self._count):
            x = 8 + index * 16
            active = index == self._current
            painter.setBrush(QColor("#2563EB") if active else QColor(255, 255, 255, 220))
            painter.setPen(QPen(QColor("#2563EB") if active else QColor("#94A3B8"), 1))
            painter.drawEllipse(QPointF(x, y), 3.2, 3.2)
