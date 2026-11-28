from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..constants import APP_DISPLAY_NAME, ICON_PATH
from .background import BackgroundWidget, StepDots
from .dialogs import MaintenanceDialog
from .pages.installer_page import InstallerPage
from .pages.setup_page import SetupPage, SetupResult
from .widgets import button


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_DISPLAY_NAME)
        if ICON_PATH.is_file():
            self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.setFixedSize(720, 720)

        self.background = BackgroundWidget()
        self.setCentralWidget(self.background)
        root = QVBoxLayout(self.background)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.pages = QStackedWidget()
        self.pages.setStyleSheet("QStackedWidget { background: transparent; }")
        self.setup = SetupPage()
        self.installer = InstallerPage()
        self.pages.addWidget(self.setup)
        self.pages.addWidget(self.installer)
        root.addWidget(self.pages, 1)
        root.addWidget(self._build_bottom_bar())

        self._setup_result: SetupResult | None = None
        self.setup.ready.connect(self._on_setup_ready)
        self.setup.changed.connect(self._update_nav)
        self.installer.busy_changed.connect(self._update_nav)
        self.pages.currentChanged.connect(lambda _index: self._update_nav())
        self._update_nav()

    def _build_bottom_bar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("BottomBar")
        bar.setFixedHeight(58)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(24, 8, 18, 10)
        layout.setSpacing(8)

        self.back_btn = button("Back", "secondary")
        self.back_btn.setMinimumWidth(88)
        self.back_btn.clicked.connect(self._go_back)
        self.next_btn = button("Next", "primary")
        self.next_btn.setMinimumWidth(88)
        self.next_btn.clicked.connect(self._go_next)
        self.dots = StepDots(2)
        self.gear_btn = QPushButton("⚙")
        self.gear_btn.setObjectName("Gear")
        self.gear_btn.setFixedSize(34, 34)
        self.gear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.gear_btn.setToolTip("Uninstall / maintenance")
        self.gear_btn.clicked.connect(self._open_maintenance)

        layout.addWidget(self.back_btn)
        layout.addStretch(1)
        layout.addWidget(self.dots)
        layout.addStretch(1)
        layout.addWidget(self.next_btn)
        layout.addWidget(self.gear_btn)
        return bar

    def _update_nav(self) -> None:
        index = self.pages.currentIndex()
        self.dots.set_current(index)
        self.back_btn.setEnabled(index == 1 and not self.installer.busy)
        if index == 0:
            self.next_btn.setVisible(True)
            self.next_btn.setEnabled(self.setup.is_ready)
        else:
            self.next_btn.setEnabled(False)
        self.gear_btn.setEnabled(not self.installer.busy)

    def _on_setup_ready(self, result: SetupResult) -> None:
        self._setup_result = result
        self.installer.set_context(result)
        self.pages.setCurrentIndex(1)
        self._update_nav()

    def _go_back(self) -> None:
        if self.pages.currentIndex() == 1 and not self.installer.busy:
            self.pages.setCurrentIndex(0)
            self._update_nav()

    def _go_next(self) -> None:
        if self.pages.currentIndex() != 0:
            return
        result = self.setup.last_result or self._setup_result
        if self.setup.is_ready and result is not None:
            self._setup_result = result
            self.installer.set_context(result)
            self.pages.setCurrentIndex(1)
            self._update_nav()

    def _open_maintenance(self) -> None:
        if self.installer.busy:
            return
        game_dir = self.setup.game.value()
        dialog = MaintenanceDialog(self, game_dir)
        dialog.exec()

    def set_page(self, name: str) -> None:
        if name in ("installer", "install") and self.setup.last_result is not None:
            self._setup_result = self.setup.last_result
            self.installer.set_context(self._setup_result)
            self.pages.setCurrentIndex(1)
        else:
            self.pages.setCurrentIndex(0)
        self._update_nav()
