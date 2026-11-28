from __future__ import annotations

import traceback
from typing import Callable

from PySide6.QtCore import QObject, QThread, Signal, Slot


class TaskWorker(QObject):
    finished = Signal(object)
    failed = Signal(str, str)
    log = Signal(str)
    progress = Signal(int, int, str)

    def __init__(self, fn: Callable) -> None:
        super().__init__()
        self._fn = fn

    @Slot()
    def run(self) -> None:
        try:
            result = self._fn(self.log.emit, self.progress.emit)
            self.finished.emit(result)
        except Exception as exc:  # noqa: BLE001 - reported to the UI
            self.failed.emit(str(exc), traceback.format_exc())


class TaskController(QObject):
    """Owns one background task and its QThread."""

    log = Signal(str)
    progress = Signal(int, int, str)
    finished = Signal(object)
    failed = Signal(str, str)
    started = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._thread: QThread | None = None
        self._worker: TaskWorker | None = None

    @property
    def busy(self) -> bool:
        return self._thread is not None and self._thread.isRunning()

    def start(self, fn: Callable) -> None:
        if self.busy:
            raise RuntimeError("A task is already running.")
        thread = QThread(self)
        worker = TaskWorker(fn)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.log.connect(self.log)
        worker.progress.connect(self.progress)
        worker.finished.connect(self._on_finished)
        worker.failed.connect(self._on_failed)
        thread.finished.connect(thread.deleteLater)
        self._thread = thread
        self._worker = worker
        thread.start()
        self.started.emit()

    @Slot(object)
    def _on_finished(self, result: object) -> None:
        self._cleanup()
        self.finished.emit(result)

    @Slot(str, str)
    def _on_failed(self, message: str, trace: str) -> None:
        self._cleanup()
        self.failed.emit(message, trace)

    def _cleanup(self) -> None:
        thread = self._thread
        worker = self._worker
        self._thread = None
        self._worker = None
        if thread is not None:
            thread.quit()
            thread.wait(2500)
        if worker is not None:
            worker.deleteLater()
