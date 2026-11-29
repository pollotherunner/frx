from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ...core.doctor import inspect_inputs
from ...core.manifest import load_installed_manifest
from ...core.models import CheckResult, GameInfo, PackageInfo, PrefixInfo
from ..dialogs import IssuesDialog, NoticeDialog, PrereqDialog
from ..widgets import Card, LogoLabel, PathField, button


@dataclass
class SetupResult:
    game: GameInfo
    prefix: PrefixInfo
    package: PackageInfo
    game_dir: Path
    prefix_dir: Path
    wine: str | None
    installed: bool = False


_INSTALLABLE_KEYS = {"dotnet", "vcrun", "winver"}
_BLOCKING_WARN_KEYS = {
    "game",
    "game_write",
    "prefix",
    "zip",
    "wine",
    "wine_required",
    "running",
    "prefix_procs",
}


def required_paths_message(items: list[str]) -> str:
    if len(items) == 1:
        return f"Fill in {items[0]}."
    if len(items) == 2:
        return f"Fill in {items[0]} and {items[1]}."
    return f"Fill in {', '.join(items[:-1])}, and {items[-1]}."


def blocking_checks(
    checks: list[CheckResult],
    include_installable: bool = False,
    ignore_zip: bool = False,
) -> list[CheckResult]:
    """Only errors and blocking warnings; never okay/info rows.

    Installable warnings are handled by PrereqDialog and do not block by
    themselves. If an install attempt already ran, include any that are still
    missing so the IssuesDialog can show them once. When LSPDFR is already
    installed, the package zip is no longer needed to reach the attach page.
    """
    blocking: list[CheckResult] = []
    for check in checks:
        if ignore_zip and check.key in {"zip", "zip_warn"}:
            continue
        if check.key in _INSTALLABLE_KEYS:
            if include_installable and check.status in ("warn", "error"):
                blocking.append(check)
            continue
        if check.status == "error" or (
            check.status == "warn" and check.key in _BLOCKING_WARN_KEYS
        ):
            blocking.append(check)
    return blocking


class SetupPage(QWidget):
    ready = Signal(object)
    changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SetupPage")
        self.settings = QSettings()
        self._busy = False
        self._ready = False
        self.last_result: SetupResult | None = None
        self.game_info: GameInfo | None = None
        self.prefix_info: PrefixInfo | None = None
        self.package_info: PackageInfo | None = None

        body = QVBoxLayout(self)
        body.setContentsMargins(44, 14, 44, 2)
        body.setSpacing(10)

        logo = LogoLabel(430)
        body.addWidget(logo, 0, Qt.AlignmentFlag.AlignHCenter)

        card = Card()
        card.layout.setContentsMargins(18, 14, 18, 14)
        card.layout.setSpacing(6)
        self.game = PathField(
            "GTA V folder",
            mode="dir",
            placeholder="/mnt/ssd/Games Binaries/GTAV",
        )
        self.prefix = PathField(
            "Wine/Proton prefix",
            mode="dir",
            placeholder="/mnt/ssd/Games Heroic/Heroic",
        )
        self.zip = PathField(
            "LSPDFR zip (Manual Install)",
            mode="file",
            file_filter="Manual Install (*.zip);;All files (*)",
            placeholder="lspdfr_049_9695_Manual_Install.zip",
        )
        self.wine = PathField(
            "Wine/Proton binary",
            mode="file",
            file_filter="All files (*)",
            placeholder="~/.config/heroic/tools/proton/GE-Proton-latest/files/bin/wine",
        )
        self.wine.set_tooltip(
            "Use the same Wine/Proton as your runner. For a Proton prefix, system "
            "wine may not attach to the running game."
        )
        for field in (self.game, self.prefix, self.zip, self.wine):
            card.layout.addWidget(field)
            field.changed.connect(self._on_changed)

        hint = QLabel(
            "The prefix must already exist. FRX does not create prefixes or "
            "download Proton/Wine."
        )
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        card.layout.addWidget(hint)
        body.addWidget(card)

        self.verify_btn = button("Verify", "primary")
        self.verify_btn.setMinimumWidth(180)
        self.verify_btn.setMinimumHeight(42)
        self.verify_btn.clicked.connect(self.verify)
        body.addWidget(self.verify_btn, 0, Qt.AlignmentFlag.AlignHCenter)

        self.status = QLabel("")
        self.status.setObjectName("StatusPill")
        self.status.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.status.setWordWrap(True)
        self.status.setMaximumWidth(560)
        self.status.setVisible(False)
        body.addWidget(self.status, 0, Qt.AlignmentFlag.AlignHCenter)
        body.addStretch(1)

        self._load_settings()

    @property
    def is_ready(self) -> bool:
        return self._ready

    # ------------------------------------------------------------- settings
    def _load_settings(self) -> None:
        env = {
            "paths/game": os.environ.get("FRX_GAME", ""),
            "paths/prefix": os.environ.get("FRX_PREFIX", ""),
            "paths/zip": os.environ.get("FRX_ZIP", ""),
            "paths/wine": os.environ.get("FRX_WINE", ""),
        }
        self.game.set_value(env["paths/game"] or self.settings.value("paths/game", ""))
        self.prefix.set_value(env["paths/prefix"] or self.settings.value("paths/prefix", ""))
        self.zip.set_value(env["paths/zip"] or self.settings.value("paths/zip", ""))
        self.wine.set_value(env["paths/wine"] or self.settings.value("paths/wine", ""))

    def _persist(self) -> None:
        self.settings.setValue("paths/game", self.game.value())
        self.settings.setValue("paths/prefix", self.prefix.value())
        self.settings.setValue("paths/zip", self.zip.value())
        self.settings.setValue("paths/wine", self.wine.value())

    def _on_changed(self, _value: str = "") -> None:
        self._persist()
        if self._ready:
            self._ready = False
            self.last_result = None
            self._set_status("Paths changed. Click Verify again.")
        self.changed.emit()

    def invalidate(self, message: str = "") -> None:
        self._ready = False
        self.last_result = None
        if message:
            self._set_status(message, "warn")
        self.changed.emit()

    # -------------------------------------------------------------- status
    def _set_status(self, text: str, tone: str = "") -> None:
        self.status.setText(text)
        self.status.setVisible(bool(text))
        self.status.setProperty("tone", tone)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)

    def _set_busy(self, busy: bool, status: str | None = None) -> None:
        self._busy = busy
        for field in (self.game, self.prefix, self.zip, self.wine):
            field.edit.setEnabled(not busy)
            field.button.setEnabled(not busy)
        self.verify_btn.setEnabled(not busy)
        if status:
            self._set_status(status)

    # -------------------------------------------------------------- verify
    def _inspect(self):
        return inspect_inputs(
            Path(self.game.value()),
            Path(self.prefix.value()),
            Path(self.zip.value()),
            self.wine.value() or None,
        )

    def verify(self) -> bool:
        if self._busy:
            return False
        self._persist()
        game_value = self.game.value()
        prefix_value = self.prefix.value()
        zip_value = self.zip.value()
        installed = bool(
            game_value and load_installed_manifest(Path(game_value)) is not None
        )

        missing: list[str] = []
        if not game_value:
            missing.append("the GTA V folder")
        if not prefix_value:
            missing.append("the Wine/Proton prefix")
        if not zip_value and not installed:
            missing.append("the LSPDFR zip")
        if missing:
            self._ready = False
            message = required_paths_message(missing)
            self._set_status(message, "error")
            IssuesDialog(
                self.window(),
                [CheckResult("paths", "Required paths", message, "error")],
            ).exec()
            return False

        self._set_busy(True, "Checking...")
        try:
            game, prefix, package, checks = self._inspect()
        finally:
            self._set_busy(False)
        self.game_info = game
        self.prefix_info = prefix
        self.package_info = package

        installable = self._installable(prefix)
        attempted = False
        if installable:
            dialog = PrereqDialog(
                self.window(), prefix, self.wine.value() or None, installable
            )
            dialog.exec()
            if not dialog.installed:
                self._ready = False
                self._set_status(
                    "Prerequisites missing. Install them to continue.",
                    "error",
                )
                return False
            attempted = True
            self._set_busy(True, "Checking again...")
            try:
                game, prefix, package, checks = self._inspect()
            finally:
                self._set_busy(False)
            self.game_info = game
            self.prefix_info = prefix
            self.package_info = package

        blocking = self._blocking(
            checks, include_installable=attempted, ignore_zip=installed
        )
        if blocking:
            self._ready = False
            self._set_status(
                "Fix the items below and click Verify again.", "error"
            )
            IssuesDialog(self.window(), blocking).exec()
            return False

        proton_warnings = [
            check
            for check in checks
            if check.key == "proton" and check.status == "warn"
        ]
        if proton_warnings:
            NoticeDialog(self.window(), proton_warnings).exec()

        self._ready = True
        self.last_result = SetupResult(
            game=game,
            prefix=prefix,
            package=package,
            game_dir=Path(self.game.value()),
            prefix_dir=Path(self.prefix.value()),
            wine=self.wine.value() or None,
            installed=installed,
        )
        self._set_status(
            "LSPDFR is already installed." if installed else "Everything is ready.",
            "ok",
        )
        self.ready.emit(self.last_result)
        return True

    @staticmethod
    def _installable(prefix: PrefixInfo) -> list[tuple[str, str, str]]:
        items: list[tuple[str, str, str]] = []
        if prefix.error or prefix.path is None:
            return items
        if not prefix.dotnet:
            items.append(
                (
                    "dotnet",
                    ".NET Framework",
                    "Not detected. Required for RAGE Plugin Hook.",
                )
            )
        if not prefix.vcrun2010:
            items.append(
                (
                    "vcrun",
                    "VC++ 2010",
                    prefix.vcrun2010_detail or "Not detected.",
                )
            )
        if prefix.windows_version:
            win_ok = (
                "Windows 10" in prefix.windows_version
                or "Windows 11" in prefix.windows_version
            )
            if not win_ok:
                items.append(
                    (
                        "win10",
                        "Windows 10 mode",
                        f"Prefix is set to {prefix.windows_version}.",
                    )
                )
        return items

    def _blocking(
        self,
        checks: list[CheckResult],
        include_installable: bool = False,
        ignore_zip: bool = False,
    ) -> list[CheckResult]:
        return blocking_checks(checks, include_installable, ignore_zip)
