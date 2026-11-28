from __future__ import annotations

from pathlib import Path

import pytest

from frx.core.errors import OperationError
from frx.core.models import Manifest
from frx.core.shortcut import create_shortcut


def _manifest(tmp_path: Path, prefix: Path) -> Manifest:
    game = tmp_path / "game"
    game.mkdir(exist_ok=True)
    (game / "RAGEPluginHook.exe").write_bytes(b"rph")
    return Manifest(
        app_version="0.1.0",
        package_version="0.4.9",
        package_build="9695",
        package_sha256="x",
        game_dir=str(game),
        prefix_dir=str(prefix),
        zip_path=str(tmp_path / "lspdfr.zip"),
        wine_bin=None,
        installed_at="2026-11-27T00:00:00",
    )


def _wine(tmp_path: Path) -> Path:
    wine = tmp_path / "wine"
    wine.write_text("#!/bin/sh\necho wine-11.0\n")
    wine.chmod(0o755)
    return wine


def test_shortcut_uses_runner_wine_and_user(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    prefix = tmp_path / "prefix"
    (prefix / "pfx").mkdir(parents=True)
    (prefix / "drive_c/users/steamuser").mkdir(parents=True)
    manifest = _manifest(tmp_path, prefix)
    shortcut = create_shortcut(manifest, str(_wine(tmp_path)), home=tmp_path / "home")
    assert shortcut.parent == tmp_path / "home"
    assert shortcut.name == "LSPDFR (attach).desktop"
    text = shortcut.read_text()
    assert "Name=LSPDFR (attach)" in text
    assert "USER=steamuser" in text
    assert "WINE=" not in text
    assert "RAGEPluginHook.exe" in text
    exec_line = next(line for line in text.splitlines() if line.startswith("Exec="))
    assert exec_line.index(str(_wine(tmp_path))) < exec_line.index("RAGEPluginHook.exe")
    assert manifest.wine_bin


def test_proton_prefix_requires_wine(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    prefix = tmp_path / "prefix"
    (prefix / "pfx").mkdir(parents=True)
    manifest = _manifest(tmp_path, prefix)
    with pytest.raises(OperationError):
        create_shortcut(manifest, home=tmp_path / "home")
