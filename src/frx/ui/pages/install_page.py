from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from ...core.attach import attach_rph
from ...core.doctor import inspect_inputs, overall_status
from ...core.errors import OperationError
from ...core.manifest import load_manifest
from ...core.models import CheckResult, GameInfo, InstallReport, PackageInfo, PrefixInfo
from ...core.payload import install_package
from ...core.prereqs import build_plan, install_prerequisites
from ...core.processes import game_processes, processes_for_prefix
from ...core.shortcut import create_shortcut
from ..tasks import TaskController
from ..widgets import Card, CheckRow, LogPanel, Page, PathField, button, page_header


class InstallPage(Page):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = QSettings()
        self.game_info: GameInfo | None = None
        self.prefix_info: PrefixInfo | None = None
        self.package_info: PackageInfo | None = None
        self.checks: list[CheckResult] = []
        self.last_report: InstallReport | None = None
        self._task_kind: str | None = None
        self._busy = False

        self.body.addWidget(
            page_header(
                "Install LSPDFR",
                "FRX installs LSPDFR and its prerequisites into the prefix you "
                "already use. It does not create prefixes, install Proton/Wine, or "
                "modify your runner.",
            )
        )

        self._build_paths_card()
        self._build_actions()
        self._build_play_card()
        self._build_checks_card()
        self._build_progress_card()
        self._build_success_card()
        self.body.addStretch(1)

        self.tasks = TaskController(self)
        self.tasks.log.connect(self._append_log)
        self.tasks.progress.connect(self._on_progress)
        self.tasks.finished.connect(self._on_task_finished)
        self.tasks.failed.connect(self._on_task_failed)
        self._load_settings()

    # ------------------------------------------------------------------ UI
    def _build_paths_card(self) -> None:
        card = Card("Paths")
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
            "Wine/Proton (required for Proton prefixes)",
            mode="file",
            file_filter="All files (*)",
            placeholder="~/.config/heroic/tools/proton/GE-Proton-latest/files/bin/wine",
        )
        self.wine.set_tooltip(
            "Use the same Wine/Proton as your runner. For a Proton prefix, system "
            "wine may not attach to the running game. On Heroic: "
            "~/.config/heroic/tools/proton/GE-Proton-latest/files/bin/wine"
        )

        for field in (self.game, self.prefix, self.zip, self.wine):
            card.layout.addWidget(field)
            field.changed.connect(lambda _value: self._persist())

        prefix_hint = QLabel(
            "The prefix must already exist (system.reg + drive_c). If it does not, "
            "launch GTA V once through Heroic/Steam and come back."
        )
        prefix_hint.setObjectName("Muted")
        prefix_hint.setWordWrap(True)
        card.layout.addWidget(prefix_hint)

        wine_hint = QLabel(
            "FRX uses winetricks + the Wine/Proton you provide to install .NET/VC++ "
            "inside the prefix. It never downloads or changes your runner."
        )
        wine_hint.setObjectName("Muted")
        wine_hint.setWordWrap(True)
        card.layout.addWidget(wine_hint)

        self.body.addWidget(card)

    def _build_actions(self) -> None:
        row = QHBoxLayout()
        row.setSpacing(10)
        self.verify_btn = button("Verify", "secondary")
        self.prereq_btn = button("Install prerequisites", "secondary")
        self.install_btn = button("Install LSPDFR", "primary")
        self.verify_btn.clicked.connect(self.verify)
        self.prereq_btn.clicked.connect(self._install_prereqs)
        self.install_btn.clicked.connect(self._install_mod)
        row.addWidget(self.verify_btn)
        row.addWidget(self.prereq_btn)
        row.addStretch(1)
        row.addWidget(self.install_btn)
        self.body.addLayout(row)
        self.prereq_btn.setEnabled(False)
        self.install_btn.setEnabled(False)

        self.summary = QLabel("Fill in the paths and click Verify.")
        self.summary.setObjectName("Muted")
        self.summary.setWordWrap(True)
        self.body.addWidget(self.summary)

    def _build_play_card(self) -> None:
        card = Card("Play")
        note = QLabel(
            "Launch GTA V through Heroic and enter story mode first. Then click "
            "Attach RPH to inject RAGE Plugin Hook into the running game."
        )
        note.setObjectName("Muted")
        note.setWordWrap(True)
        self.attach_btn = button("Attach RPH", "primary")
        self.shortcut_play_btn = button("Create shortcut in Home", "secondary")
        self.attach_btn.clicked.connect(self._attach_rph)
        self.shortcut_play_btn.clicked.connect(self._create_shortcut)
        row = QHBoxLayout()
        row.addWidget(self.attach_btn)
        row.addWidget(self.shortcut_play_btn)
        row.addStretch(1)
        self.attach_status = QLabel(
            "The game must be running, with BattlEye disabled in the Rockstar Launcher."
        )
        self.attach_status.setObjectName("Muted")
        self.attach_status.setWordWrap(True)
        card.layout.addWidget(note)
        card.layout.addLayout(row)
        card.layout.addWidget(self.attach_status)
        self.body.addWidget(card)

    def _build_checks_card(self) -> None:
        card = Card("Diagnostics")
        self.checks_layout = QVBoxLayout()
        self.checks_layout.setSpacing(8)
        self.checks_placeholder = QLabel("Click Verify to run diagnostics.")
        self.checks_placeholder.setObjectName("Muted")
        self.checks_layout.addWidget(self.checks_placeholder)
        card.layout.addLayout(self.checks_layout)
        self.checks_card = card
        self.body.addWidget(card)

    def _build_progress_card(self) -> None:
        card = Card("Progress")
        self.progress_label = QLabel("Waiting.")
        self.progress_label.setObjectName("Muted")
        self.progress_label.setWordWrap(True)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.log_panel = LogPanel()
        card.layout.addWidget(self.progress_label)
        card.layout.addWidget(self.progress_bar)
        card.layout.addWidget(self.log_panel)
        card.setVisible(False)
        self.progress_card = card
        self.body.addWidget(card)

    def _build_success_card(self) -> None:
        card = Card("Installation complete")
        self.success_text = QLabel("")
        self.success_text.setWordWrap(True)
        self.success_text.setObjectName("Muted")
        row = QHBoxLayout()
        self.shortcut_btn = button("Create shortcut in Home", "primary")
        self.open_btn = button("Open game folder", "secondary")
        self.how_btn = button("How to play", "secondary")
        self.shortcut_btn.clicked.connect(self._create_shortcut)
        self.open_btn.clicked.connect(self._open_game_folder)
        self.how_btn.clicked.connect(self._show_how_to_play)
        row.addWidget(self.shortcut_btn)
        row.addWidget(self.open_btn)
        row.addWidget(self.how_btn)
        row.addStretch(1)
        card.layout.addWidget(self.success_text)
        card.layout.addLayout(row)
        card.setVisible(False)
        self.success_card = card
        self.body.addWidget(card)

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

    # ------------------------------------------------------------- verify
    def verify(self) -> bool:
        if self._busy:
            return False
        self._persist()
        game_text = self.game.value()
        prefix_text = self.prefix.value()
        zip_text = self.zip.value()

        if not game_text or not prefix_text or not zip_text:
            self._clear_checks()
            self.checks = [
                CheckResult(
                    "paths",
                    "Required paths",
                    "Fill in the GTA V folder, the prefix, and the manual zip.",
                    "error",
                )
            ]
            self._populate_checks(self.checks)
            self.summary.setText("Fill in the three required paths.")
            self.prereq_btn.setEnabled(False)
            self.install_btn.setEnabled(False)
            return False

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            game, prefix, package, checks = inspect_inputs(
                Path(game_text), Path(prefix_text), Path(zip_text), self.wine.value() or None
            )
        finally:
            QApplication.restoreOverrideCursor()

        self.game_info = game
        self.prefix_info = prefix
        self.package_info = package
        self.checks = checks
        self._populate_checks(checks)

        game_ok = not game.error and game.edition == "legacy"
        package_ok = not package.error and package.required_ok
        prefix_ok = not prefix.error and prefix.path is not None
        self.install_btn.setEnabled(not self._busy and game_ok and package_ok and game.writable)
        self.prereq_btn.setEnabled(not self._busy and prefix_ok)

        status = overall_status(checks)
        if status == "error":
            summary = "There are errors in the diagnostics. Fix the red items before installing."
        elif prefix_ok and not prefix.dotnet:
            summary = (
                "The .NET Framework was not detected in the prefix. Use "
                "'Install prerequisites' before playing."
            )
        elif status == "warn":
            summary = "There are warnings, but you can continue."
        else:
            summary = "Ready to install."
        if game.platform == "epic":
            summary += (
                " Epic/Heroic: start GTA V through Heroic and enter story mode "
                "before running the LSPDFR shortcut."
            )
        self.summary.setText(summary)
        return game_ok and package_ok

    def _clear_checks(self) -> None:
        while self.checks_layout.count():
            item = self.checks_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _populate_checks(self, checks: list[CheckResult]) -> None:
        self._clear_checks()
        if not checks:
            placeholder = QLabel("Click Verify to run diagnostics.")
            placeholder.setObjectName("Muted")
            self.checks_layout.addWidget(placeholder)
            return
        for check in checks:
            self.checks_layout.addWidget(CheckRow(check))

    # ---------------------------------------------------------- prereqs
    def _install_prereqs(self) -> None:
        if self._busy:
            return
        if not self.verify():
            return
        if self.prefix_info is None or self.prefix_info.path is None:
            QMessageBox.warning(self, "Invalid prefix", "Select a valid prefix.")
            return
        running = processes_for_prefix(self.prefix_info.path)
        if running:
            QMessageBox.warning(
                self,
                "Close the game",
                "Wine processes are open in this prefix. Close GTA V, the Rockstar "
                "Launcher, and the runner before installing .NET.",
            )
            return
        plan = build_plan(self.prefix_info)
        missing = []
        if plan.needs_dotnet:
            missing.append(".NET Framework 4.7.2")
        if plan.needs_vcrun:
            missing.append("VC++ 2010")
        detail = "\n".join(f"• {item}" for item in missing) or "Set the prefix to Windows 10"
        answer = QMessageBox.question(
            self,
            "Install prerequisites",
            "FRX will install into the prefix:\n\n"
            f"{detail}\n\n"
            "This can take 10–15 minutes, download about 3 GB, and open .NET "
            "installer windows. The game must be closed.\n\nContinue?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if answer != QMessageBox.Yes:
            return

        def job(log, progress):
            return install_prerequisites(
                self.prefix_info, self.wine.value() or None, log=log, progress=progress
            )

        self._start_task("prereqs", job)

    # ------------------------------------------------------------- install
    def _install_mod(self) -> None:
        if self._busy:
            return
        if not self.verify():
            return
        if self.game_info is None or self.package_info is None:
            return
        if not self.game_info.writable:
            QMessageBox.warning(self, "No permission", "The GTA V folder is not writable.")
            return
        running = game_processes(Path(self.game.value()))
        if running:
            QMessageBox.warning(
                self,
                "Close the game",
                "GTA V/RAGEPluginHook is running. Close the game before installing.",
            )
            return
        if self.prefix_info is not None and not self.prefix_info.dotnet:
            answer = QMessageBox.question(
                self,
                ".NET not installed",
                "The .NET Framework was not detected in the prefix. Without it, RPH "
                "will not start. You can install the mod now and install .NET later.\n\n"
                "Continue anyway?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return
        if self.game_info.edition != "legacy":
            QMessageBox.critical(self, "Wrong edition", "This package is for GTA V Legacy.")
            return

        game_dir = Path(self.game.value())
        prefix_dir = Path(self.prefix.value())
        package = self.package_info
        wine_value = self.wine.value() or None

        def job(log, progress):
            return install_package(
                game_dir,
                package,
                prefix_dir,
                wine_value,
                preserve_configs=True,
                overwrite_rph_ini=True,
                progress=progress,
                log=log,
            )

        self._start_task("install", job)

    # -------------------------------------------------------------- tasks
    def _start_task(self, kind: str, job) -> None:
        self._task_kind = kind
        self._set_busy(True)
        self.progress_card.setVisible(True)
        self.log_panel.clear()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_label.setText("Starting...")
        self.tasks.start(job)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        for field in (self.game.edit, self.prefix.edit, self.zip.edit, self.wine.edit):
            field.setEnabled(not busy)
        for widget in (self.verify_btn, self.prereq_btn, self.install_btn):
            widget.setEnabled(not busy)
        if busy:
            self.install_btn.setEnabled(False)
            self.prereq_btn.setEnabled(False)
            self.verify_btn.setEnabled(False)

    def _append_log(self, text: str) -> None:
        self.progress_card.setVisible(True)
        self.log_panel.append_line(text)

    def _on_progress(self, current: int, total: int, label: str) -> None:
        self.progress_card.setVisible(True)
        if total > 0:
            self.progress_bar.setRange(0, total)
            self.progress_bar.setValue(min(current, total))
        else:
            self.progress_bar.setRange(0, 0)
        self.progress_label.setText(label)

    def _on_task_finished(self, result: object) -> None:
        kind = self._task_kind
        self._task_kind = None
        self._set_busy(False)
        if kind == "prereqs":
            self.progress_label.setText("Prerequisites installed.")
            self.verify()
            QMessageBox.information(
                self,
                "Prerequisites",
                "The prerequisites were installed. Check the diagnostics before playing.",
            )
        elif kind == "install" and isinstance(result, InstallReport):
            self.last_report = result
            self.progress_bar.setRange(0, 1)
            self.progress_bar.setValue(1)
            self.progress_label.setText("LSPDFR installed successfully.")
            self.success_text.setText(
                f"LSPDFR {result.manifest.package_version or ''} "
                f"(build {result.manifest.package_build or '?'}) installed in "
                f"{result.manifest.game_dir}.\n"
                f"{result.installed} files installed, {result.overwritten} overwritten, "
                f"{result.kept} kept. Backup: {result.backup_dir}.\n"
                "Epic/Heroic: open GTA V through Heroic, enter story mode, then "
                "run the LSPDFR shortcut. The shortcut attaches RPH; it does not "
                "start the game on Epic."
            )
            self.success_card.setVisible(True)
            self.verify()
            QMessageBox.information(
                self,
                "Installation complete",
                "LSPDFR is installed. Create the 'LSPDFR (attach)' shortcut. "
                "On Epic/Heroic, launch GTA V through Heroic first, enter story "
                "mode, then run the shortcut. See 'How to play'.",
            )

    def _on_task_failed(self, message: str, trace: str) -> None:
        self._task_kind = None
        self._set_busy(False)
        self.progress_label.setText("The operation failed.")
        self.progress_card.setVisible(True)
        self.log_panel.append_line("")
        self.log_panel.append_line(trace)
        QMessageBox.critical(self, "Failed", message[:3000])
        self.verify()

    # ---------------------------------------------------------- play / success
    def _attach_rph(self) -> None:
        self._persist()
        game = self.game.value()
        prefix = self.prefix.value()
        if not game or not prefix:
            QMessageBox.warning(self, "Attach RPH", "Fill in the GTA V folder and the prefix first.")
            return
        try:
            pid = attach_rph(Path(game), Path(prefix), self.wine.value() or None)
        except OperationError as exc:
            self.attach_status.setText(str(exc))
            QMessageBox.warning(self, "Attach RPH", str(exc))
            return
        self.attach_status.setText(
            f"RAGE Plugin Hook started (PID {pid}). Switch to GTA V; the game may "
            "freeze for a few seconds while LSPDFR loads."
        )
        QMessageBox.information(
            self,
            "Attach RPH",
            "RAGE Plugin Hook was started. Switch to GTA V. The game may freeze "
            "for a few seconds while LSPDFR loads.",
        )

    def _create_shortcut(self) -> None:
        game = self.game.value()
        if not game:
            QMessageBox.warning(self, "Shortcut", "Select the GTA V folder first.")
            return
        manifest = load_manifest(Path(game))
        if manifest is None:
            QMessageBox.warning(
                self,
                "Shortcut",
                "No FRX installation was found for this game folder. Install LSPDFR first.",
            )
            return
        try:
            shortcut = create_shortcut(manifest, self.wine.value() or None)
        except (OperationError, OSError) as exc:
            QMessageBox.critical(self, "Shortcut", str(exc))
            return
        QMessageBox.information(
            self,
            "Shortcut created",
            f"Created the shortcut at:\n{shortcut}\n\n"
            "Launch GTA V through your runner, enter story mode, then run the "
            "'LSPDFR (attach)' shortcut. It does not start GTA V on Epic/Heroic; "
            "it only attaches RAGE Plugin Hook to the running game. You do not "
            "need to open FRX to play.",
        )

    def _open_game_folder(self) -> None:
        if self.game.value():
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.game.value()))

    def _show_how_to_play(self) -> None:
        wine = self.wine.value() or "wine"
        prefix = self.prefix.value()
        game = self.game.value()
        heroic = (
            "<b>Heroic / Epic</b><br>"
            "Launch GTA V through Heroic, enter <b>story mode</b>, then click "
            "<b>Attach RPH</b> in FRX or run the <b>LSPDFR (attach)</b> shortcut. "
            "Do <b>not</b> use the shortcut to "
            "start the game: RPH would open the Rockstar Launcher without the Epic "
            "authentication and it may show <i>Buy now</i>."
        )
        steam = (
            "<b>Steam</b><br>"
            "Paste this launch option into GTA V properties and start the game "
            "through Steam:"
            "<br><code>$(echo %command% | sed -r \"s/proton waitforexitandrun .*/proton waitforexitandrun/\") "
            "\"$STEAM_COMPAT_INSTALL_PATH/RAGEPluginHook.exe\"</code>"
        )
        wine_text = (
            "<b>Wine/Lutris</b><br>"
            f"<code>env WINEPREFIX=\"{prefix}\" \"{wine}\" "
            f"\"{game}/RAGEPluginHook.exe\"</code>"
        )
        text = (
            "<p><b>RAGEPluginHook.exe</b> loads LSPDFR — not GTA5.exe. On Linux it "
            "must run in the same prefix and with the same Wine/Proton as the game.</p>"
            f"<p>{heroic}</p><p>{steam}</p><p>{wine_text}</p>"
            "<p><b>Epic/Heroic:</b> also disable <b>BattlEye</b> in "
            "Rockstar Games Launcher > Settings > General. The -nobattleye "
            "flag alone does not stop GTA5_BE.exe from starting.</p>"
            "<p><b>Important:</b> use story mode only. Do not enter GTA Online with mods.</p>"
        )
        box = QMessageBox(self)
        box.setWindowTitle("How to play")
        box.setTextFormat(Qt.RichText)
        box.setText(text)
        box.setStandardButtons(QMessageBox.Close)
        box.exec()
