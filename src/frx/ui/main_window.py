from __future__ import annotations

from pathlib import Path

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
from ..core.manifest import load_installed_manifest
from .background import BackgroundWidget, StepDots
from .dialogs import MaintenanceDialog
from .pages.attach_page import AttachPage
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
        self.attach = AttachPage()
        self.pages.addWidget(self.setup)
        self.pages.addWidget(self.installer)
        self.pages.addWidget(self.attach)
        root.addWidget(self.pages, 1)
        root.addWidget(self._build_bottom_bar())

        self._setup_result: SetupResult | None = None
        self.setup.ready.connect(self._on_setup_ready)
        self.setup.changed.connect(self._update_nav)
        self.installer.busy_changed.connect(self._update_nav)
        self.installer.installed.connect(self._on_install_finished)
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
        self.dots = StepDots(3)
        self.gear_btn = QPushButton("⚙")
        self.gear_btn.setObjectName("Gear")
        self.gear_btn.setFixedSize(34, 34)
        self.gear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.gear_btn.setToolTip("Uninstall")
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
        busy = self.installer.busy
        self.dots.set_current(index)
        self.back_btn.setEnabled(index in (1, 2) and not busy)
        self.next_btn.setVisible(index == 0)
        self.next_btn.setEnabled(index == 0 and self.setup.is_ready and not busy)
        self.gear_btn.setEnabled(not busy)

    def _show_result(self, result: SetupResult) -> None:
        self._setup_result = result
        if result.installed:
            self.attach.set_context(result)
            self.pages.setCurrentIndex(2)
        else:
            self.installer.set_context(result)
            self.pages.setCurrentIndex(1)
        self._update_nav()

    def _on_setup_ready(self, result: SetupResult) -> None:
        self._show_result(result)

    def _on_install_finished(self, _report: object) -> None:
        result = self._setup_result or self.setup.last_result
        if result is not None:
            result.installed = True
            self._setup_result = result
            self.attach.set_context(result)
        self.pages.setCurrentIndex(2)
        self._update_nav()

    def _go_back(self) -> None:
        if self.pages.currentIndex() in (1, 2) and not self.installer.busy:
            self.pages.setCurrentIndex(0)
            self._update_nav()

    def _go_next(self) -> None:
        if self.pages.currentIndex() != 0:
            return
        result = self.setup.last_result or self._setup_result
        if self.setup.is_ready and result is not None:
            self._show_result(result)

    def _open_maintenance(self) -> None:
        if self.installer.busy:
            return
        game_dir = self.setup.game.value()
        installed_before = bool(
            game_dir and load_installed_manifest(Path(game_dir)) is not None
        )
        dialog = MaintenanceDialog(self, game_dir)
        dialog.exec()
        self.attach.refresh()
        installed_after = bool(
            game_dir and load_installed_manifest(Path(game_dir)) is not None
        )
        if installed_before and not installed_after:
            self.setup.invalidate(
                "LSPDFR was uninstalled. Click Verify to install again."
            )
            self._setup_result = None
            if self.pages.currentIndex() == 2:
                self.pages.setCurrentIndex(0)
            self._update_nav()

    def set_page(self, name: str) -> None:
        result = self.setup.last_result
        if name in ("installer", "install") and result is not None:
            self._setup_result = result
            self.installer.set_context(result)
            self.pages.setCurrentIndex(1)
        elif name == "attach" and result is not None:
            self._setup_result = result
            self.attach.set_context(result)
            self.pages.setCurrentIndex(2)
        else:
            self.pages.setCurrentIndex(0)
        self._update_nav()
