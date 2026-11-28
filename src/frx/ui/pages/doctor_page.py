from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from ...core.doctor import build_checks, overall_status
from ...core.game import inspect_game
from ...core.models import CheckResult
from ...core.paths import app_data_dir, logs_dir
from ...core.payload import inspect_package
from ...core.prefix import resolve_prefix
from ..widgets import Card, CheckRow, Page, PathField, button, page_header


class DoctorPage(Page):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = QSettings()
        self.checks: list[CheckResult] = []

        self.body.addWidget(
            page_header(
                "Doctor",
                "Diagnostics for the paths, prefix, and package. Nothing is changed here.",
            )
        )

        paths_card = Card("Paths")
        self.game = PathField("GTA V folder", "dir", placeholder="/mnt/ssd/Games Binaries/GTAV")
        self.prefix = PathField("Wine/Proton prefix", "dir", placeholder="/mnt/ssd/Games Heroic/Heroic")
        self.zip = PathField(
            "LSPDFR zip",
            "file",
            "Manual Install (*.zip);;All files (*)",
            "lspdfr_049_9695_Manual_Install.zip",
        )
        self.wine = PathField(
            "Wine/Proton (optional)",
            "file",
            "All files (*)",
            "Leave empty to use wine from PATH",
        )
        for field in (self.game, self.prefix, self.zip, self.wine):
            paths_card.layout.addWidget(field)
        self.verify_btn = button("Verify everything", "primary")
        self.verify_btn.clicked.connect(self.verify)
        paths_card.layout.addWidget(self.verify_btn, 0, Qt.AlignLeft)
        self.body.addWidget(paths_card)

        self.summary = QLabel("Click Verify everything.")
        self.summary.setObjectName("Muted")
        self.summary.setWordWrap(True)
        self.body.addWidget(self.summary)

        results_card = Card("Results")
        self.checks_layout = QVBoxLayout()
        self.checks_layout.setSpacing(8)
        results_card.layout.addLayout(self.checks_layout)
        self.results_card = results_card
        self.body.addWidget(results_card)

        tools_card = Card("Tools")
        tools_row = QHBoxLayout()
        logs_btn = button("Open logs folder", "secondary")
        data_btn = button("Open data folder", "secondary")
        copy_btn = button("Copy diagnostics", "secondary")
        export_btn = button("Export diagnostics", "secondary")
        logs_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(logs_dir()))))
        data_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(app_data_dir()))))
        copy_btn.clicked.connect(self._copy)
        export_btn.clicked.connect(self._export)
        for widget in (logs_btn, data_btn, copy_btn, export_btn):
            tools_row.addWidget(widget)
        tools_row.addStretch(1)
        tools_card.layout.addLayout(tools_row)
        self.body.addWidget(tools_card)
        self.body.addStretch(1)

        self._load_settings()

    def _load_settings(self) -> None:
        self.game.set_value(self.settings.value("paths/game", ""))
        self.prefix.set_value(self.settings.value("paths/prefix", ""))
        self.zip.set_value(self.settings.value("paths/zip", ""))
        self.wine.set_value(self.settings.value("paths/wine", ""))

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        current = self.settings.value("paths/game", "")
        if current:
            self.game.set_value(current)
        current = self.settings.value("paths/prefix", "")
        if current:
            self.prefix.set_value(current)

    def verify(self) -> None:
        if not self.game.value() or not self.prefix.value() or not self.zip.value():
            self._clear()
            self.checks = [
                CheckResult(
                    "paths",
                    "Paths",
                    "Fill in the GTA V folder, the prefix, and the zip.",
                    "error",
                )
            ]
            self._populate()
            self.summary.setText("Missing paths.")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            game = inspect_game(Path(self.game.value()))
            prefix = resolve_prefix(Path(self.prefix.value()))
            package = inspect_package(Path(self.zip.value()))
            self.checks = build_checks(game, prefix, package, self.wine.value() or None)
        finally:
            QApplication.restoreOverrideCursor()
        self._populate()
        status = overall_status(self.checks)
        if status == "ok":
            self.summary.setText("Everything looks good.")
        elif status == "warn":
            self.summary.setText("There are warnings; see the yellow items.")
        else:
            self.summary.setText("There are errors; see the red items.")

    def _clear(self) -> None:
        while self.checks_layout.count():
            item = self.checks_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _populate(self) -> None:
        self._clear()
        for check in self.checks:
            self.checks_layout.addWidget(CheckRow(check))
        self.results_card.setVisible(bool(self.checks))

    def _text(self) -> str:
        lines = [
            f"FRX Doctor — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"GTA V: {self.game.value()}",
            f"Prefix: {self.prefix.value()}",
            f"Zip: {self.zip.value()}",
            f"Wine: {self.wine.value() or '(PATH)'}",
            "",
        ]
        for check in self.checks:
            lines.append(f"[{check.status.upper()}] {check.title}: {check.detail}")
        return "\n".join(lines)

    def _copy(self) -> None:
        QGuiApplication.clipboard().setText(self._text())
        QMessageBox.information(self, "Diagnostics", "Diagnostics copied to the clipboard.")

    def _export(self) -> None:
        target = app_data_dir() / f"doctor-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(self._text(), encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(self, "Export", f"Could not save: {exc}")
            return
        QMessageBox.information(self, "Diagnostics", f"Saved to:\n{target}")
