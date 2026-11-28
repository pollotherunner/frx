from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..constants import LOGO_PATH
from ..core.models import CheckResult


def dialog_start(value: str, mode: str) -> tuple[Path, str | None]:
    """Pick a valid starting directory and optional file for QFileDialog."""
    raw = (value or "").strip()
    if raw:
        expanded = Path(raw).expanduser()
        if mode == "dir":
            if expanded.is_dir():
                return expanded, None
            if expanded.is_file():
                return expanded.parent, None
            if expanded.parent.is_dir():
                return expanded.parent, None
        else:
            if expanded.is_file():
                return expanded.parent, expanded.name
            if expanded.is_dir():
                return expanded, None
            if expanded.parent.is_dir():
                return expanded.parent, expanded.name
    base = Path.home()
    if mode != "dir":
        downloads = base / "Downloads"
        if downloads.is_dir():
            base = downloads
    return base, None


class Page(QWidget):
    """Scrollable page with a comfortable content column."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        content = QWidget()
        self.body = QVBoxLayout(content)
        self.body.setContentsMargins(34, 30, 34, 34)
        self.body.setSpacing(18)
        self.body.setSizeConstraint(QLayout.SetMinimumSize)
        self.content = content
        scroll.setWidget(content)
        outer.addWidget(scroll)


def page_header(title: str, subtitle: str) -> QWidget:
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 2)
    layout.setSpacing(6)
    title_label = QLabel(title)
    title_label.setObjectName("PageTitle")
    subtitle_label = QLabel(subtitle)
    subtitle_label.setObjectName("PageSubtitle")
    subtitle_label.setWordWrap(True)
    layout.addWidget(title_label)
    layout.addWidget(subtitle_label)
    return widget


class Card(QFrame):
    def __init__(self, title: str | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 18, 20, 20)
        self.layout.setSpacing(14)
        if title:
            label = QLabel(title)
            label.setObjectName("SectionTitle")
            self.layout.addWidget(label)


class PathField(QWidget):
    changed = Signal(str)

    def __init__(
        self,
        label: str,
        mode: str = "dir",
        file_filter: str = "All files (*)",
        placeholder: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.mode = mode
        self.file_filter = file_filter
        self.setMinimumHeight(66)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.label = QLabel(label)
        self.label.setObjectName("FieldLabel")
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        self.edit = QLineEdit()
        self.edit.setMinimumHeight(38)
        self.edit.setPlaceholderText(placeholder)
        self.edit.textChanged.connect(self.changed)
        self.button = QPushButton("Browse")
        self.button.setMinimumHeight(38)
        self.button.setObjectName("Browse")
        self.button.clicked.connect(self._browse)
        row.addWidget(self.edit, 1)
        row.addWidget(self.button)
        layout.addWidget(self.label)
        layout.addLayout(row)

    def _browse(self) -> None:
        start_dir, start_file = dialog_start(self.edit.text(), self.mode)
        dialog = QFileDialog(self, "Select folder" if self.mode == "dir" else "Select file")
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        dialog.setDirectory(str(start_dir))
        dialog.setMinimumSize(920, 620)
        if self.mode == "dir":
            dialog.setFileMode(QFileDialog.FileMode.Directory)
            dialog.setOption(QFileDialog.Option.ShowDirsOnly, True)
        else:
            dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
            filters = [part.strip() for part in self.file_filter.split(";;") if part.strip()]
            if filters:
                dialog.setNameFilters(filters)
            if start_file:
                dialog.selectFile(start_file)
        dialog.raise_()
        dialog.activateWindow()
        if dialog.exec() and dialog.selectedFiles():
            self.edit.setText(dialog.selectedFiles()[0])

    def value(self) -> str:
        return self.edit.text().strip()

    def set_value(self, value: str) -> None:
        self.edit.setText(value)

    def set_placeholder(self, value: str) -> None:
        self.edit.setPlaceholderText(value)

    def set_tooltip(self, value: str) -> None:
        self.edit.setToolTip(value)
        self.button.setToolTip(value)


class CheckRow(QFrame):
    def __init__(self, result: CheckResult, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("CheckRow")
        self.setMinimumHeight(56)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 11, 14, 11)
        layout.setSpacing(12)
        dot = QLabel("●")
        dot.setFixedWidth(14)
        dot.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        colors = {
            "ok": "#38D39F",
            "warn": "#F5B041",
            "error": "#FF6B7A",
            "info": "#6FB2FF",
        }
        dot.setStyleSheet(f"color: {colors.get(result.status, '#6FB2FF')}; font-size: 13px;")
        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.setSpacing(2)
        title = QLabel(result.title)
        title.setStyleSheet("font-weight: 700; color: #DCE8F8;")
        detail = QLabel(result.detail)
        detail.setObjectName("Muted")
        detail.setWordWrap(True)
        text.addWidget(title)
        text.addWidget(detail)
        layout.addWidget(dot)
        layout.addLayout(text, 1)


class LogPanel(QPlainTextEdit):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Log")
        self.setReadOnly(True)
        self.setMaximumBlockCount(2500)
        self.setMinimumHeight(170)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def append_line(self, text: str) -> None:
        self.appendPlainText(text)
        bar = self.verticalScrollBar()
        bar.setValue(bar.maximum())


class LogoLabel(QLabel):
    def __init__(self, width: int = 190, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        pixmap = QPixmap(str(LOGO_PATH))
        if not pixmap.isNull():
            scaled = pixmap.scaledToWidth(width, Qt.SmoothTransformation)
            self.setPixmap(scaled)
            self.setFixedSize(scaled.size())
        self.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)


def button(text: str, variant: str = "secondary") -> QPushButton:
    widget = QPushButton(text)
    widget.setProperty("variant", variant)
    widget.setCursor(Qt.PointingHandCursor)
    return widget


def icon_button(text: str, variant: str = "secondary") -> QPushButton:
    return button(text, variant)
