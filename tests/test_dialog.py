from __future__ import annotations

import os
from pathlib import Path

from frx.ui.widgets import dialog_start


def _qt_app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def test_dialog_start_empty_dir_uses_home(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    assert dialog_start("", "dir") == (tmp_path, None)


def test_dialog_start_file_uses_downloads(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "Downloads").mkdir()
    assert dialog_start("", "file") == (tmp_path / "Downloads", None)


def test_dialog_start_existing_file_selects_it(tmp_path: Path) -> None:
    target = tmp_path / "lspdfr.zip"
    target.write_bytes(b"zip")
    start_dir, name = dialog_start(str(target), "file")
    assert start_dir == tmp_path
    assert name == "lspdfr.zip"


def test_dialog_start_tilde_dir(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "Games").mkdir()
    assert dialog_start("~/Games", "dir") == (tmp_path / "Games", None)


def test_path_field_directory_picker(tmp_path: Path, monkeypatch) -> None:
    _qt_app()
    from PySide6.QtWidgets import QFileDialog

    from frx.ui.widgets import PathField

    field = PathField("Game folder", mode="dir")
    seen: dict[str, object] = {}

    def fake(parent, caption, directory, options=QFileDialog.Option(0)):
        seen["caption"] = caption
        seen["options"] = options
        return str(tmp_path)

    monkeypatch.setattr(QFileDialog, "getExistingDirectory", fake)
    field._browse()

    assert field.value() == str(tmp_path)
    assert seen["caption"] == "Select folder"
    assert seen["options"] & QFileDialog.Option.ShowDirsOnly
    assert seen["options"] & QFileDialog.Option.DontUseNativeDialog


def test_path_field_file_picker(tmp_path: Path, monkeypatch) -> None:
    _qt_app()
    from PySide6.QtWidgets import QFileDialog

    from frx.ui.widgets import PathField

    target = tmp_path / "lspdfr.zip"
    target.write_bytes(b"zip")
    field = PathField(
        "LSPDFR zip",
        mode="file",
        file_filter="Manual Install (*.zip);;All files (*)",
    )
    seen: dict[str, object] = {}

    def fake(parent, caption, directory, filters, options=QFileDialog.Option(0)):
        seen["caption"] = caption
        seen["filters"] = filters
        seen["options"] = options
        return str(target), "Manual Install (*.zip)"

    monkeypatch.setattr(QFileDialog, "getOpenFileName", fake)
    field._browse()

    assert field.value() == str(target)
    assert seen["caption"] == "Select file"
    assert seen["filters"] == "Manual Install (*.zip);;All files (*)"
    assert seen["options"] & QFileDialog.Option.DontUseNativeDialog
