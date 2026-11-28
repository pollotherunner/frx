from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from ...core.attach import attach_rph
from ...core.errors import OperationError
from ...core.manifest import load_manifest
from ...core.models import InstallReport
from ...core.payload import install_package
from ...core.processes import game_processes
from ...core.shortcut import create_shortcut
from ..tasks import TaskController
from ..widgets import Card, LogoLabel, button
from .setup_page import SetupResult


class InstallerPage(QWidget):
    busy_changed = Signal(bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("InstallerPage")
        self.result: SetupResult | None = None
        self.last_report: InstallReport | None = None
        self._busy = False

        body = QVBoxLayout(self)
        body.setContentsMargins(44, 14, 44, 2)
        body.setSpacing(10)

        logo = LogoLabel(300)
        body.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)

        card = Card()
        card.layout.setContentsMargins(20, 16, 20, 18)
        card.layout.setSpacing(10)

        title = QLabel("Install LSPDFR")
        title.setObjectName("PageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        card.layout.addWidget(title)

        subtitle = QLabel(
            "Paths verified. FRX will copy LSPDFR, RAGE Plugin Hook, and the "
            "bundled ScannerFix."
        )
        subtitle.setObjectName("Muted")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        subtitle.setWordWrap(True)
        card.layout.addWidget(subtitle)

        self.summary = QLabel("")
        self.summary.setObjectName("Muted")
        self.summary.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.summary.setWordWrap(True)
        card.layout.addWidget(self.summary)

        self.install_btn = button("Install LSPDFR", "primary")
        self.install_btn.setMinimumWidth(240)
        self.install_btn.setMinimumHeight(46)
        self.install_btn.clicked.connect(self._install)
        card.layout.addWidget(self.install_btn, 0, Qt.AlignmentFlag.AlignHCenter)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        card.layout.addWidget(self.progress)

        self.status = QLabel("Waiting for verification.")
        self.status.setObjectName("Muted")
        self.status.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.status.setWordWrap(True)
        card.layout.addWidget(self.status)

        self.success = QWidget()
        success_layout = QVBoxLayout(self.success)
        success_layout.setContentsMargins(0, 4, 0, 0)
        success_layout.setSpacing(8)
        self.success_label = QLabel("")
        self.success_label.setObjectName("Muted")
        self.success_label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.success_label.setWordWrap(True)
        success_layout.addWidget(self.success_label)
        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.attach_btn = button("Attach RPH", "primary")
        self.shortcut_btn = button("Create shortcut in Home", "secondary")
        self.attach_btn.clicked.connect(self._attach_rph)
        self.shortcut_btn.clicked.connect(self._create_shortcut)
        actions.addStretch(1)
        actions.addWidget(self.attach_btn)
        actions.addWidget(self.shortcut_btn)
        actions.addStretch(1)
        success_layout.addLayout(actions)
        self.success.setVisible(False)
        card.layout.addWidget(self.success)

        body.addWidget(card)
        body.addStretch(1)

        self.tasks = TaskController(self)
        self.tasks.log.connect(self._on_log)
        self.tasks.progress.connect(self._on_progress)
        self.tasks.finished.connect(self._on_finished)
        self.tasks.failed.connect(self._on_failed)

    @property
    def busy(self) -> bool:
        return self._busy

    def set_context(self, result: SetupResult) -> None:
        self.result = result
        self.last_report = None
        self._busy = False
        self.success.setVisible(False)
        self.progress.setVisible(False)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.install_btn.setText("Install LSPDFR")
        self.install_btn.setEnabled(True)
        self.attach_btn.setEnabled(True)
        self.shortcut_btn.setEnabled(True)
        game = result.game
        package = result.package
        self.summary.setText(
            f"{game.edition.title()} build {game.build_text}  •  "
            f"LSPDFR {package.version or '?'} (build {package.build or '?'})\n"
            f"{result.game_dir}\n"
            f"Prefix: {result.prefix_dir}"
        )
        self.status.setObjectName("Muted")
        self.status.setText("Ready to install.")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    # -------------------------------------------------------------- install
    def _install(self) -> None:
        if self._busy or self.result is None:
            return
        running = game_processes(self.result.game_dir)
        if running:
            QMessageBox.warning(
                self,
                "Close the game",
                "GTA V/RAGEPluginHook is running. Close the game before installing.",
            )
            return
        self._set_busy(True)
        self.success.setVisible(False)
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        self.progress.setValue(0)
        self.status.setObjectName("Muted")
        self.status.setText("Installing...")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

        result = self.result

        def job(log, progress):
            return install_package(
                result.game_dir,
                result.package,
                result.prefix_dir,
                result.wine,
                preserve_configs=True,
                overwrite_rph_ini=True,
                progress=progress,
                log=log,
            )

        self.tasks.start(job)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.install_btn.setEnabled(not busy)
        self.attach_btn.setEnabled(not busy)
        self.shortcut_btn.setEnabled(not busy)
        self.busy_changed.emit(busy)

    def _on_log(self, text: str) -> None:
        self.status.setText(text[-220:])

    def _on_progress(self, current: int, total: int, label: str) -> None:
        self.progress.setVisible(True)
        if total > 0:
            self.progress.setRange(0, total)
            self.progress.setValue(min(current, total))
        else:
            self.progress.setRange(0, 0)
        self.status.setText(label[-220:])

    def _on_finished(self, result: object) -> None:
        self._set_busy(False)
        if not isinstance(result, InstallReport):
            return
        self.last_report = result
        self.progress.setRange(0, 1)
        self.progress.setValue(1)
        self.status.setObjectName("StatusOk")
        self.status.setText("Installation complete.")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.install_btn.setText("Installed")
        self.install_btn.setEnabled(False)
        self.success.setVisible(True)
        self.success_label.setText(
            f"LSPDFR {result.manifest.package_version or '?'} installed. "
            f"{result.installed} files copied, FRX ScannerFix included in "
            "Plugins/LSPDFR.\n"
            "Launch GTA V through Heroic/Steam, enter story mode, then Attach RPH."
        )

    def _on_failed(self, message: str, trace: str) -> None:
        self._set_busy(False)
        self.progress.setVisible(False)
        self.status.setObjectName("StatusError")
        self.status.setText("Installation failed: " + message[:300])
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        QMessageBox.critical(self, "Installation failed", message[:3000])

    # --------------------------------------------------------------- after
    def _attach_rph(self) -> None:
        if self.result is None:
            return
        try:
            pid = attach_rph(
                Path(self.result.game_dir),
                Path(self.result.prefix_dir),
                self.result.wine,
            )
        except (OperationError, OSError) as exc:
            QMessageBox.warning(self, "Attach RPH", str(exc))
            return
        QMessageBox.information(
            self,
            "Attach RPH",
            f"RAGE Plugin Hook started (PID {pid}). Switch to GTA V; the game may "
            "freeze for a few seconds while LSPDFR loads.",
        )

    def _create_shortcut(self) -> None:
        if self.result is None:
            return
        manifest = load_manifest(self.result.game_dir)
        if manifest is None:
            QMessageBox.warning(
                self,
                "Shortcut",
                "No FRX installation was found for this game folder.",
            )
            return
        try:
            shortcut = create_shortcut(manifest, self.result.wine)
        except (OperationError, OSError) as exc:
            QMessageBox.critical(self, "Shortcut", str(exc))
            return
        QMessageBox.information(
            self,
            "Shortcut created",
            f"Created the shortcut at:\n{shortcut}\n\n"
            "Launch GTA V through Heroic/Steam, enter story mode, then run the "
            "shortcut. It attaches RAGE Plugin Hook to the running game.",
        )
