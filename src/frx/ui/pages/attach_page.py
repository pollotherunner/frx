from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from ...core.attach import attach_rph
from ...core.errors import OperationError
from ...core.manifest import load_installed_manifest
from ...core.models import Manifest
from ...core.scripts import create_attach_script
from ...core.shortcut import create_shortcut
from ..widgets import Card, LogoLabel, button
from .setup_page import SetupResult


class AttachPage(QWidget):
    """Final step: attach RPH or save an attach script."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("AttachPage")
        self.result: SetupResult | None = None
        self.manifest: Manifest | None = None

        body = QVBoxLayout(self)
        body.setContentsMargins(44, 14, 44, 2)
        body.setSpacing(10)

        logo = LogoLabel(300)
        body.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)

        card = Card()
        card.layout.setContentsMargins(20, 16, 20, 18)
        card.layout.setSpacing(10)

        title = QLabel("Attach RAGE Plugin Hook")
        title.setObjectName("PageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        card.layout.addWidget(title)

        subtitle = QLabel(
            "LSPDFR is installed. Launch GTA V through Heroic/Steam, enter "
            "story mode, then attach RAGE Plugin Hook to the running game."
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

        self.attach_btn = button("Attach RPH", "primary")
        self.attach_btn.setMinimumWidth(240)
        self.attach_btn.setMinimumHeight(46)
        self.attach_btn.clicked.connect(self._attach)
        card.layout.addWidget(self.attach_btn, 0, Qt.AlignmentFlag.AlignHCenter)

        actions = QWidget()
        actions_layout = QHBoxLayout(actions)
        actions_layout.setContentsMargins(0, 0, 0, 0)
        actions_layout.setSpacing(8)
        self.script_btn = button("Create script…", "secondary")
        self.script_btn.setToolTip(
            "Save a .sh script that attaches RPH to a running GTA V."
        )
        self.script_btn.clicked.connect(self._create_script)
        self.shortcut_btn = button("Create shortcut", "secondary")
        self.shortcut_btn.setToolTip("Create an attach shortcut in your home folder.")
        self.shortcut_btn.clicked.connect(self._create_shortcut)
        actions_layout.addStretch(1)
        actions_layout.addWidget(self.script_btn)
        actions_layout.addWidget(self.shortcut_btn)
        actions_layout.addStretch(1)
        card.layout.addWidget(actions)

        self.status = QLabel("")
        self.status.setObjectName("Muted")
        self.status.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.status.setWordWrap(True)
        self.status.setVisible(False)
        card.layout.addWidget(self.status)

        body.addWidget(card)
        body.addStretch(1)

    def set_context(self, result: SetupResult) -> None:
        self.result = result
        self._set_status("", "")
        self.refresh()

    def refresh(self) -> None:
        if self.result is None:
            self.manifest = None
            self.summary.setText("Verify the paths on the setup page first.")
            self._set_enabled(False)
            return
        self.manifest = load_installed_manifest(Path(self.result.game_dir))
        if self.manifest is None:
            self.summary.setText(
                f"No FRX installation was found for {self.result.game_dir}."
            )
            self._set_enabled(False)
            return
        self.summary.setText(
            f"LSPDFR {self.manifest.package_version or '?'} "
            f"(build {self.manifest.package_build or '?'}) — installed\n"
            f"{self.manifest.game_dir}"
        )
        self._set_enabled(True)

    def _set_enabled(self, enabled: bool) -> None:
        for widget in (self.attach_btn, self.script_btn, self.shortcut_btn):
            widget.setEnabled(enabled)

    def _set_status(self, text: str, tone: str = "muted") -> None:
        names = {"ok": "StatusOk", "error": "StatusError"}
        self.status.setText(text)
        self.status.setObjectName(names.get(tone, "Muted"))
        self.status.setVisible(bool(text))
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    def _wine_value(self) -> str | None:
        if self.result is not None and self.result.wine:
            return self.result.wine
        if self.manifest is not None:
            return self.manifest.wine_bin
        return None

    def _current_manifest(self) -> Manifest | None:
        if self.manifest is None or self.result is None:
            return None
        return replace(
            self.manifest,
            game_dir=str(self.result.game_dir),
            prefix_dir=str(self.result.prefix_dir),
            wine_bin=self._wine_value(),
        )

    def _attach(self) -> None:
        if self.result is None:
            return
        try:
            pid = attach_rph(
                Path(self.result.game_dir),
                Path(self.result.prefix_dir),
                self._wine_value(),
            )
        except (OperationError, OSError) as exc:
            self._set_status(str(exc), "error")
            return
        self._set_status(
            f"RAGE Plugin Hook started (PID {pid}). Switch to GTA V; the game "
            "may freeze for a few seconds while LSPDFR loads.",
            "ok",
        )

    def _create_script(self) -> None:
        manifest = self._current_manifest()
        if manifest is None:
            return
        default = Path.home() / "LSPDFR-attach.sh"
        selected, _ = QFileDialog.getSaveFileName(
            self,
            "Save attach script",
            str(default),
            "Shell script (*.sh);;All files (*)",
            options=QFileDialog.Option.DontUseNativeDialog,
        )
        if not selected:
            return
        try:
            script = create_attach_script(
                manifest,
                Path(selected),
                self._wine_value(),
            )
        except (OperationError, OSError) as exc:
            self._set_status(f"Could not create script: {exc}", "error")
            return
        self._set_status(
            f"Script created: {script}\n"
            "Run it after GTA V is in story mode.",
            "ok",
        )

    def _create_shortcut(self) -> None:
        manifest = self._current_manifest()
        if manifest is None:
            return
        try:
            shortcut = create_shortcut(manifest, self._wine_value())
        except (OperationError, OSError) as exc:
            self._set_status(f"Could not create shortcut: {exc}", "error")
            return
        self._set_status(f"Shortcut created: {shortcut}", "ok")
        QMessageBox.information(
            self,
            "Shortcut created",
            f"Created the shortcut at:\n{shortcut}\n\n"
            "Launch GTA V through Heroic/Steam, enter story mode, then run the "
            "shortcut. It attaches RAGE Plugin Hook to the running game.",
        )
