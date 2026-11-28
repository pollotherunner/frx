from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QWidget,
)

from ...core.manifest import load_manifest
from ...core.models import Manifest, UninstallPlan, UninstallReport
from ...core.payload import apply_uninstall, plan_uninstall
from ..tasks import TaskController
from ..widgets import Card, LogPanel, Page, PathField, button, page_header


class MaintenancePage(Page):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = QSettings()
        self.manifest: Manifest | None = None
        self.plan: UninstallPlan | None = None
        self._busy = False

        self.body.addWidget(
            page_header(
                "Maintenance",
                "Uninstall LSPDFR without deleting your plugins or settings. "
                "The prefix, .NET, and your runner are never touched.",
            )
        )

        self._build_install_card()
        self._build_options_card()
        self._build_actions()
        self._build_plan_card()
        self._build_log_card()
        self.body.addStretch(1)

        self.tasks = TaskController(self)
        self.tasks.log.connect(self._append_log)
        self.tasks.progress.connect(self._on_progress)
        self.tasks.finished.connect(self._on_task_finished)
        self.tasks.failed.connect(self._on_task_failed)

        self.game.set_value(self.settings.value("paths/game", ""))

    def _build_install_card(self) -> None:
        card = Card("Registered installation")
        self.game = PathField(
            "GTA V folder",
            mode="dir",
            placeholder="/mnt/ssd/Games Binaries/GTAV",
        )
        self.load_btn = button("Load installation", "secondary")
        self.load_btn.clicked.connect(self._load)
        row = QHBoxLayout()
        row.addWidget(self.game, 1)
        row.addWidget(self.load_btn, 0, Qt.AlignBottom)
        card.layout.addLayout(row)
        self.info = QLabel("Select the game folder and click Load installation.")
        self.info.setObjectName("Muted")
        self.info.setWordWrap(True)
        card.layout.addWidget(self.info)
        self.body.addWidget(card)

    def _build_options_card(self) -> None:
        card = Card("Uninstall options")
        self.keep_user_data = QCheckBox("Keep user settings and plugins")
        self.keep_user_data.setChecked(True)
        self.keep_user_data.setToolTip(
            "Keeps lspdfr.ini, keys.ini, data/custom, and plugins/LSPDFR."
        )
        self.remove_rph = QCheckBox("Also remove RAGE Plugin Hook and support DLLs")
        self.remove_rph.setChecked(False)
        self.remove_rph.setToolTip(
            "Leave unchecked if you use other RAGE Plugin Hook plugins."
        )
        self.restore_configs = QCheckBox("Restore original configuration files")
        self.restore_configs.setChecked(True)
        self.restore_configs.setToolTip(
            "Restores commandline.txt, RagePluginHook.ini, and startup.rphs if they "
            "were not modified after installation."
        )
        for checkbox in (self.keep_user_data, self.remove_rph, self.restore_configs):
            checkbox.stateChanged.connect(self._invalidate_plan)
            card.layout.addWidget(checkbox)
        note = QLabel(
            "Removed files go to the FRX trash folder; the prefix and .NET are "
            "never touched."
        )
        note.setObjectName("Muted")
        note.setWordWrap(True)
        card.layout.addWidget(note)
        self.body.addWidget(card)

    def _build_actions(self) -> None:
        row = QHBoxLayout()
        self.preview_btn = button("Preview uninstall", "secondary")
        self.repair_btn = button("Repair (coming soon)", "secondary")
        self.repair_btn.setEnabled(False)
        self.repair_btn.setToolTip("Not implemented yet. Use the manual zip to reinstall.")
        self.uninstall_btn = button("Uninstall LSPDFR", "danger")
        self.uninstall_btn.setEnabled(False)
        self.preview_btn.clicked.connect(self._preview)
        self.uninstall_btn.clicked.connect(self._uninstall)
        row.addWidget(self.preview_btn)
        row.addWidget(self.repair_btn)
        row.addStretch(1)
        row.addWidget(self.uninstall_btn)
        self.body.addLayout(row)
        self.preview_btn.setEnabled(False)
        self.uninstall_btn.setEnabled(False)

    def _build_plan_card(self) -> None:
        card = Card("Preview")
        self.plan_view = QPlainTextEdit()
        self.plan_view.setObjectName("Log")
        self.plan_view.setReadOnly(True)
        self.plan_view.setMinimumHeight(220)
        card.layout.addWidget(self.plan_view)
        self.plan_card = card
        self.body.addWidget(card)

    def _build_log_card(self) -> None:
        card = Card("Log")
        self.log_view = LogPanel()
        card.layout.addWidget(self.log_view)
        card.setVisible(False)
        self.log_card = card
        self.body.addWidget(card)

    # ------------------------------------------------------------- load
    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        current = self.settings.value("paths/game", "")
        if current and current != self.game.value():
            self.game.set_value(current)
        if self.game.value() and self.manifest is None:
            self._load()

    def _load(self) -> None:
        path = self.game.value()
        if not path:
            QMessageBox.warning(self, "Game folder", "Select the GTA V folder.")
            return
        self.settings.setValue("paths/game", path)
        manifest = load_manifest(Path(path))
        self.manifest = manifest
        self.plan = None
        self.uninstall_btn.setEnabled(False)
        if manifest is None:
            self.info.setText(
                "No FRX installation was found for this folder. If LSPDFR was "
                "installed by another method, there is no manifest to uninstall."
            )
            self.preview_btn.setEnabled(False)
            self.plan_view.clear()
            return
        self.preview_btn.setEnabled(True)
        self.info.setText(
            f"LSPDFR {manifest.package_version or '?'} "
            f"(build {manifest.package_build or '?'}) — installed on {manifest.installed_at}.\n"
            f"Prefix: {manifest.prefix_dir}\n"
            f"Registered files: {len(manifest.files)}\n"
            f"Backup: {manifest.backup_dir or '—'}"
        )

    # ------------------------------------------------------------- plan
    def _invalidate_plan(self) -> None:
        self.plan = None
        self.uninstall_btn.setEnabled(False)
        if self.manifest is not None:
            self.plan_view.setPlainText("Options changed. Click Preview uninstall again.")

    def _preview(self) -> None:
        if self.manifest is None:
            return
        plan = plan_uninstall(
            self.manifest,
            keep_user_data=self.keep_user_data.isChecked(),
            remove_rph=self.remove_rph.isChecked(),
            restore_configs=self.restore_configs.isChecked(),
        )
        self.plan = plan
        lines: list[str] = []
        lines.append(
            f"Remove: {plan.remove_count}  |  Restore: {plan.restore_count}  |  "
            f"Keep: {plan.keep_count}"
        )
        lines.append("")
        lines.append("=== FILES ===")
        for entry in plan.entries:
            marker = {
                "remove": "[-]",
                "restore": "[r]",
                "keep": "[=]",
                "missing": "[?]",
            }.get(entry.kind, "[?]")
            lines.append(f"{marker} {entry.path}  — {entry.reason}")
        lines.append("")
        lines.append("=== CONFIGURATION ===")
        for entry in plan.configs:
            marker = {
                "remove": "[-]",
                "restore": "[r]",
                "keep": "[=]",
                "missing": "[?]",
            }.get(entry.kind, "[?]")
            lines.append(f"{marker} {entry.path}  — {entry.reason}")
        if plan.shortcut:
            lines.append("")
            lines.append(f"Shortcut to remove: {plan.shortcut}")
        if plan.manifest_paths:
            lines.append("")
            lines.append("Manifests to remove:")
            for path in plan.manifest_paths:
                lines.append(f"  {path}")
        self.plan_view.setPlainText("\n".join(lines))
        self.uninstall_btn.setEnabled(plan.remove_count + plan.restore_count > 0)
        if plan.remove_count + plan.restore_count == 0:
            QMessageBox.information(
                self,
                "Nothing to remove",
                "The preview found no files that can be removed with the current options.",
            )

    # ------------------------------------------------------------- uninstall
    def _uninstall(self) -> None:
        if self._busy or self.manifest is None or self.plan is None:
            return
        plan = self.plan
        answer = QMessageBox.question(
            self,
            "Uninstall LSPDFR",
            f"Remove {plan.remove_count} files and restore {plan.restore_count}?\n\n"
            "Removed files go to the FRX trash folder. The prefix, .NET, VC++, and "
            "your runner will not be changed.\n\nContinue?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        manifest = self.manifest

        def job(log, progress):
            return apply_uninstall(manifest, plan, progress=progress, log=log)

        self._set_busy(True)
        self.log_card.setVisible(True)
        self.log_view.clear()
        self.tasks.start(job)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        for widget in (
            self.game.edit,
            self.load_btn,
            self.preview_btn,
            self.uninstall_btn,
            self.keep_user_data,
            self.remove_rph,
            self.restore_configs,
        ):
            widget.setEnabled(not busy)
        self.repair_btn.setEnabled(False)
        if busy:
            self.uninstall_btn.setEnabled(False)

    def _append_log(self, text: str) -> None:
        self.log_card.setVisible(True)
        self.log_view.append_line(text)

    def _on_progress(self, current: int, total: int, label: str) -> None:
        self.log_card.setVisible(True)
        if total:
            self.plan_view.setPlainText(f"Uninstalling {current}/{total}...\n{label}")

    def _on_task_finished(self, result: object) -> None:
        self._set_busy(False)
        if isinstance(result, UninstallReport):
            QMessageBox.information(
                self,
                "Uninstall complete",
                f"Removed: {result.removed}\nRestored: {result.restored}\n"
                f"Kept: {result.kept}\n\nTrash: {result.trash_dir}",
            )
        self.manifest = None
        self.plan = None
        self.info.setText("Uninstall complete. No registered installation.")
        self.preview_btn.setEnabled(False)
        self.uninstall_btn.setEnabled(False)
        self.plan_view.clear()

    def _on_task_failed(self, message: str, trace: str) -> None:
        self._set_busy(False)
        self.log_card.setVisible(True)
        self.log_view.append_line(trace)
        QMessageBox.critical(self, "Failed", message[:3000])
