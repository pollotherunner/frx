from __future__ import annotations

from pathlib import Path

from frx.ui.widgets import dialog_start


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
