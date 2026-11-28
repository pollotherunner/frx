from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFrame,
    QGraphicsBlurEffect,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core.manifest import load_manifest
from ..core.models import CheckResult, Manifest, PrefixInfo, UninstallPlan, UninstallReport
from ..core.payload import apply_uninstall, plan_uninstall
from ..core.prereqs import install_prerequisites
from ..core.processes import processes_for_prefix
from .tasks import TaskController
from .widgets import LogPanel, button


class BlurDialog(QDialog):
    """Light modal dialog that blurs the main window behind it."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setModal(True)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self._blur: QGraphicsBlurEffect | None = None

    def showEvent(self, event) -> None:  # noqa: N802
        parent = self.parentWidget()
        if parent is not None and self._blur is None:
            self._blur = QGraphicsBlurEffect(parent)
            self._blur.setBlurRadius(12)
            parent.setGraphicsEffect(self._blur)
        super().showEvent(event)

    def done(self, result: int) -> None:
        parent = self.parentWidget()
        if parent is not None and self._blur is not None:
            parent.setGraphicsEffect(None)
            self._blur = None
        super().done(result)


class InfoRow(QFrame):
    def __init__(
        self,
        title: str,
        detail: str,
        status: str = "info",
        action: QWidget | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("InfoRow")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        dot = QLabel("●")
        dot.setFixedWidth(12)
        dot.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        colors = {
            "ok": "#059669",
            "warn": "#D97706",
            "error": "#DC2626",
            "info": "#2563EB",
        }
        dot.setStyleSheet(f"color: {colors.get(status, '#2563EB')}; font-size: 12px;")

        text = QVBoxLayout()
        text.setContentsMargins(0, 0, 0, 0)
        text.setSpacing(2)
        title_label = QLabel(title)
        title_label.setStyleSheet("font-weight: 700; color: #0F172A;")
        detail_label = QLabel(detail)
        detail_label.setObjectName("Muted")
        detail_label.setWordWrap(True)
        text.addWidget(title_label)
        text.addWidget(detail_label)

        layout.addWidget(dot)
        layout.addLayout(text, 1)
        if action is not None:
            layout.addWidget(action, 0, Qt.AlignmentFlag.AlignVCenter)


class PrereqDialog(BlurDialog):
    """Installable prerequisites missing from the prefix."""

    def __init__(
        self,
        parent: QWidget,
        prefix: PrefixInfo,
        wine_value: str | None,
        items: list[tuple[str, str, str]],
    ) -> None:
        super().__init__(parent)
        self.prefix = prefix
        self.wine_value = wine_value
        self.installed = False
        self._busy = False
        self.setWindowTitle("Install prerequisites")
        self.setMinimumWidth(560)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        title = QLabel("Install prerequisites")
        title.setObjectName("PageTitle")
        title.setStyleSheet("font-size: 21px;")
        layout.addWidget(title)
        subtitle = QLabel(
            "These are missing from the prefix and FRX can install them for you."
        )
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        self._install_buttons: list[QWidget] = []
        for key, item_title, item_detail in items:
            action = button("Install", "primary")
            action.setMinimumWidth(84)
            action.clicked.connect(self._install)
            self._install_buttons.append(action)
            layout.addWidget(InfoRow(item_title, item_detail, "warn", action))

        self.status = QLabel("")
        self.status.setObjectName("Muted")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        self.log = LogPanel()
        self.log.setMaximumHeight(88)
        self.log.setVisible(False)
        layout.addWidget(self.log)

        row = QHBoxLayout()
        row.addStretch(1)
        self.close_btn = button("Close", "secondary")
        self.close_btn.clicked.connect(self.reject)
        row.addWidget(self.close_btn)
        layout.addLayout(row)

        self.tasks = TaskController(self)
        self.tasks.log.connect(self._on_log)
        self.tasks.progress.connect(self._on_progress)
        self.tasks.finished.connect(self._on_finished)
        self.tasks.failed.connect(self._on_failed)

    def _install(self) -> None:
        if self._busy or self.prefix.path is None:
            return
        running = processes_for_prefix(self.prefix.path)
        if running:
            self.status.setText(
                "Close GTA V, the Rockstar Launcher, and the runner before installing."
            )
            self.status.setObjectName("StatusError")
            self.status.style().unpolish(self.status)
            self.status.style().polish(self.status)
            return

        self._set_busy(True)
        self.installed = False
        self.status.setObjectName("Muted")
        self.status.setText("Starting...")
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        self.progress.setValue(0)
        self.log.setVisible(True)
        self.log.clear()
        self.tasks.start(
            lambda log, progress: install_prerequisites(
                self.prefix,
                self.wine_value,
                log=log,
                progress=progress,
            )
        )

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        for widget in self._install_buttons:
            widget.setEnabled(not busy)
        self.close_btn.setEnabled(not busy)

    def _on_log(self, text: str) -> None:
        self.log.append_line(text)
        self.status.setText(text)

    def _on_progress(self, current: int, total: int, label: str) -> None:
        self.progress.setVisible(True)
        if total > 0:
            self.progress.setRange(0, total)
            self.progress.setValue(min(current, total))
        else:
            self.progress.setRange(0, 0)
        self.status.setText(label)

    def _on_finished(self, result: object) -> None:
        self._set_busy(False)
        self.installed = True
        self.progress.setRange(0, 1)
        self.progress.setValue(1)
        self.status.setObjectName("StatusOk")
        self.status.setText("Prerequisites installed.")
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.accept()

    def _on_failed(self, message: str, trace: str) -> None:
        self._set_busy(False)
        self.log.setVisible(True)
        self.log.append_line("")
        self.log.append_line(trace)
        self.status.setObjectName("StatusError")
        self.status.setText("Installation failed: " + message[:500])
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)


class IssuesDialog(BlurDialog):
    """Blocking problems that FRX cannot fix automatically."""

    def __init__(self, parent: QWidget, issues: list[CheckResult]) -> None:
        super().__init__(parent)
        self.setWindowTitle("Fix these items")
        self.setMinimumWidth(560)
        self.setMaximumHeight(640)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        title = QLabel("Cannot continue")
        title.setObjectName("PageTitle")
        title.setStyleSheet("font-size: 21px;")
        layout.addWidget(title)
        subtitle = QLabel(
            "Only the items that block the installation are listed. Fix them "
            "and click Verify again; this window does not change anything."
        )
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        content = QWidget()
        rows = QVBoxLayout(content)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.setSpacing(8)
        for issue in issues:
            rows.addWidget(InfoRow(issue.title, issue.detail, issue.status))
        rows.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content)
        scroll.setMinimumHeight(220)
        layout.addWidget(scroll, 1)

        row = QHBoxLayout()
        row.addStretch(1)
        close_btn = button("Close", "secondary")
        close_btn.clicked.connect(self.reject)
        row.addWidget(close_btn)
        layout.addLayout(row)


class NoticeDialog(BlurDialog):
    """Non-blocking warning popup; the user can continue."""

    def __init__(self, parent: QWidget, notices: list[CheckResult]) -> None:
        super().__init__(parent)
        self.setWindowTitle("Warning")
        self.setMinimumWidth(560)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        title = QLabel("Warning")
        title.setObjectName("PageTitle")
        title.setStyleSheet("font-size: 21px;")
        layout.addWidget(title)
        subtitle = QLabel(
            "FRX was not tested with this version. You can continue, but keep "
            "that in mind if something behaves differently."
        )
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        for notice in notices:
            layout.addWidget(InfoRow(notice.title, notice.detail, notice.status))

        row = QHBoxLayout()
        row.addStretch(1)
        continue_btn = button("Continue", "primary")
        continue_btn.clicked.connect(self.accept)
        row.addWidget(continue_btn)
        layout.addLayout(row)


class MaintenanceDialog(BlurDialog):
    """Uninstall options, opened by the gear button."""

    def __init__(self, parent: QWidget, game_dir: str) -> None:
        super().__init__(parent)
        self.game_dir = Path(game_dir).expanduser() if game_dir else None
        self.manifest: Manifest | None = None
        self.plan: UninstallPlan | None = None
        self._busy = False
        self.setWindowTitle("Uninstall")
        self.setMinimumWidth(580)
        self.setMaximumHeight(680)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        title = QLabel("Uninstall")
        title.setObjectName("PageTitle")
        title.setStyleSheet("font-size: 21px;")
        layout.addWidget(title)

        subtitle = QLabel(
            "Uninstall LSPDFR without deleting your plugins or settings."
        )
        subtitle.setObjectName("Muted")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        self.info = QLabel("")
        self.info.setObjectName("Muted")
        self.info.setWordWrap(True)
        layout.addWidget(self.info)

        self.options = QFrame()
        self.options.setObjectName("InfoRow")
        options_layout = QVBoxLayout(self.options)
        options_layout.setContentsMargins(12, 10, 12, 10)
        options_layout.setSpacing(8)
        self.keep_user_data = QCheckBox("Keep user settings and plugins")
        self.keep_user_data.setChecked(True)
        self.keep_user_data.setToolTip(
            "Keeps lspdfr.ini, keys.ini, data/custom, and plugins/LSPDFR "
            "(including ScannerFix)."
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
            options_layout.addWidget(checkbox)
        layout.addWidget(self.options)

        self.plan_view = QPlainTextEdit()
        self.plan_view.setObjectName("Log")
        self.plan_view.setReadOnly(True)
        self.plan_view.setMaximumHeight(120)
        self.plan_view.setVisible(False)
        layout.addWidget(self.plan_view)

        self.status = QLabel("")
        self.status.setObjectName("Muted")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setVisible(False)
        layout.addWidget(self.progress)

        self.log = LogPanel()
        self.log.setMaximumHeight(88)
        self.log.setVisible(False)
        layout.addWidget(self.log)

        row = QHBoxLayout()
        self.preview_btn = button("Preview uninstall", "secondary")
        self.uninstall_btn = button("Uninstall LSPDFR", "danger")
        self.close_btn = button("Close", "secondary")
        self.preview_btn.clicked.connect(self._preview)
        self.uninstall_btn.clicked.connect(self._uninstall)
        self.close_btn.clicked.connect(self.reject)
        row.addWidget(self.preview_btn)
        row.addStretch(1)
        row.addWidget(self.uninstall_btn)
        row.addWidget(self.close_btn)
        layout.addLayout(row)

        self.tasks = TaskController(self)
        self.tasks.log.connect(self._on_log)
        self.tasks.progress.connect(self._on_progress)
        self.tasks.finished.connect(self._on_finished)
        self.tasks.failed.connect(self._on_failed)

        self._load()

    def _load(self) -> None:
        if self.game_dir is None:
            self.info.setText("Select the GTA V folder on the setup page first.")
            self._disable()
            return
        self.manifest = load_manifest(self.game_dir)
        if self.manifest is None:
            self.info.setText(
                f"No FRX installation was found for {self.game_dir}. "
                "There is no manifest to uninstall."
            )
            self._disable()
            return
        self.info.setText(
            f"LSPDFR {self.manifest.package_version or '?'} "
            f"(build {self.manifest.package_build or '?'}) — installed on "
            f"{self.manifest.installed_at}.\n"
            f"Game: {self.manifest.game_dir}\n"
            f"Prefix: {self.manifest.prefix_dir}\n"
            f"Registered files: {len(self.manifest.files)}"
        )

    def _disable(self) -> None:
        for widget in (
            self.options,
            self.preview_btn,
            self.uninstall_btn,
        ):
            widget.setEnabled(False)

    def _invalidate_plan(self) -> None:
        self.plan = None
        self.uninstall_btn.setEnabled(False)
        if self.manifest is not None:
            self.status.setText("Options changed. Click Preview uninstall again.")

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        for widget in (
            self.options,
            self.preview_btn,
            self.uninstall_btn,
            self.close_btn,
        ):
            widget.setEnabled(not busy)
        if busy:
            self.uninstall_btn.setEnabled(False)

    def _preview(self) -> None:
        if self.manifest is None:
            return
        self.plan = plan_uninstall(
            self.manifest,
            keep_user_data=self.keep_user_data.isChecked(),
            remove_rph=self.remove_rph.isChecked(),
            restore_configs=self.restore_configs.isChecked(),
        )
        lines = [
            f"Remove: {self.plan.remove_count}  |  "
            f"Restore: {self.plan.restore_count}  |  "
            f"Keep: {self.plan.keep_count}",
            "",
        ]
        for entry in self.plan.entries:
            marker = {"remove": "[-]", "restore": "[r]", "keep": "[=]", "missing": "[?]"}.get(
                entry.kind, "[?]"
            )
            lines.append(f"{marker} {entry.path}  — {entry.reason}")
        if self.plan.shortcut:
            lines.append("")
            lines.append(f"Shortcut to remove: {self.plan.shortcut}")
        self.plan_view.setPlainText("\n".join(lines))
        self.plan_view.setVisible(True)
        self.status.setText("Preview ready.")
        self.uninstall_btn.setEnabled(
            self.plan.remove_count + self.plan.restore_count > 0
        )

    def _uninstall(self) -> None:
        if self._busy or self.manifest is None or self.plan is None:
            return
        if self.plan.remove_count + self.plan.restore_count == 0:
            self.status.setText("Nothing to remove with the current options.")
            return
        answer = QMessageBox.question(
            self,
            "Uninstall LSPDFR",
            f"Remove {self.plan.remove_count} files and restore "
            f"{self.plan.restore_count}?\n\n"
            "Removed files go to the FRX trash folder. The prefix, .NET, VC++, and "
            "your runner will not be changed.\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        manifest = self.manifest
        plan = self.plan
        self._set_busy(True)
        self.status.setText("Uninstalling...")
        self.progress.setVisible(True)
        self.progress.setRange(0, 0)
        self.progress.setValue(0)
        self.log.setVisible(True)
        self.log.clear()
        self.tasks.start(
            lambda log, progress: apply_uninstall(
                manifest, plan, progress=progress, log=log
            )
        )

    def _on_log(self, text: str) -> None:
        self.log.append_line(text)

    def _on_progress(self, current: int, total: int, label: str) -> None:
        self.progress.setVisible(True)
        if total > 0:
            self.progress.setRange(0, total)
            self.progress.setValue(min(current, total))
        else:
            self.progress.setRange(0, 0)
        self.status.setText(label)

    def _on_finished(self, result: object) -> None:
        self._set_busy(False)
        self.progress.setRange(0, 1)
        self.progress.setValue(1)
        if isinstance(result, UninstallReport):
            self.status.setObjectName("StatusOk")
            self.status.setText(
                f"Uninstall complete — removed {result.removed}, restored "
                f"{result.restored}, kept {result.kept}."
            )
            self.status.style().unpolish(self.status)
            self.status.style().polish(self.status)
        self.manifest = None
        self.plan = None
        self.preview_btn.setEnabled(False)
        self.uninstall_btn.setEnabled(False)

    def _on_failed(self, message: str, trace: str) -> None:
        self._set_busy(False)
        self.log.setVisible(True)
        self.log.append_line("")
        self.log.append_line(trace)
        self.status.setObjectName("StatusError")
        self.status.setText("Uninstall failed: " + message[:500])
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
