from __future__ import annotations

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from ..constants import BACKGROUND_DIR


class BackgroundWidget(QWidget):
    """Full-window LSPDFR photo background with a slow crossfade."""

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

        self._current = 0
        self._next = 1 if len(self._pixmaps) > 1 else 0
        self._fade = 0.0
        self._fading = False

        self._slide_timer = QTimer(self)
        self._slide_timer.setInterval(9000)
        self._slide_timer.timeout.connect(self._start_fade)
        if len(self._pixmaps) > 1:
            self._slide_timer.start()

        self._fade_timer = QTimer(self)
        self._fade_timer.setInterval(30)
        self._fade_timer.timeout.connect(self._tick)

    def _start_fade(self) -> None:
        if len(self._pixmaps) < 2:
            return
        self._next = (self._current + 1) % len(self._pixmaps)
        self._fade = 0.0
        self._fading = True
        self._fade_timer.start()

    def _tick(self) -> None:
        self._fade = min(1.0, self._fade + 0.035)
        if self._fade >= 1.0:
            self._current = self._next
            self._fading = False
            self._fade_timer.stop()
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        rect = self.rect()
        if not self._pixmaps:
            painter.fillRect(rect, QColor("#EEF3F8"))
            return

        self._draw(painter, self._pixmaps[self._current], 1.0, rect)
        if self._fading and self._next != self._current:
            self._draw(painter, self._pixmaps[self._next], self._fade, rect)

        # Keep the photo visible, but light enough for dark text and the logo.
        painter.setOpacity(1.0)
        painter.fillRect(rect, QColor(255, 255, 255, 100))

    def _draw(self, painter: QPainter, pixmap: QPixmap, opacity: float, rect) -> None:
        painter.setOpacity(opacity)
        scaled = pixmap.scaled(
            rect.size(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        x = (rect.width() - scaled.width()) // 2
        y = (rect.height() - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)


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
