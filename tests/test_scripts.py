from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from frx.core.errors import OperationError
from frx.core.models import Manifest
from frx.core.scripts import create_attach_script


def _manifest(tmp_path: Path, prefix: Path, wine: Path | None = None) -> Manifest:
    game = tmp_path / "game"
    game.mkdir(exist_ok=True)
    (game / "RAGEPluginHook.exe").write_bytes(b"rph")
    return Manifest(
        app_version="0.1.3",
        package_version="0.4.9",
        package_build="9695",
        package_sha256="x",
        game_dir=str(game),
        prefix_dir=str(prefix),
        zip_path=str(tmp_path / "lspdfr.zip"),
        wine_bin=str(wine) if wine else None,
        installed_at="2026-11-29T00:00:00",
    )


def _wine(tmp_path: Path) -> Path:
    wine = tmp_path / "wine"
    wine.write_text("#!/bin/sh\necho wine-11.0\n")
    wine.chmod(0o755)
    return wine


def test_create_attach_script_is_executable_and_valid(tmp_path: Path) -> None:
    prefix = tmp_path / "prefix"
    (prefix / "drive_c/users/steamuser").mkdir(parents=True)
    wine = _wine(tmp_path)
    manifest = _manifest(tmp_path, prefix)

    script = create_attach_script(manifest, tmp_path / "attach", str(wine))

    assert script == tmp_path / "attach.sh"
    assert script.stat().st_mode & 0o111
    text = script.read_text()
    assert text.startswith("#!/usr/bin/env bash")
    assert str(tmp_path / "game") in text
    assert str(prefix) in text
    assert str(wine) in text
    assert "RAGEPluginHook.exe" in text
    assert "steamuser" in text
    subprocess.run(["bash", "-n", str(script)], check=True)


def test_create_attach_script_keeps_sh_suffix(tmp_path: Path) -> None:
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    manifest = _manifest(tmp_path, prefix)

    script = create_attach_script(manifest, tmp_path / "my attach.sh")

    assert script.name == "my attach.sh"
    assert "WINE=wine" in script.read_text()


def test_create_attach_script_requires_rph(tmp_path: Path) -> None:
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    manifest = _manifest(tmp_path, prefix)
    (tmp_path / "game" / "RAGEPluginHook.exe").unlink()

    with pytest.raises(OperationError, match="RAGEPluginHook"):
        create_attach_script(manifest, tmp_path / "attach")


def test_create_attach_script_requires_wine_for_proton(tmp_path: Path) -> None:
    prefix = tmp_path / "prefix"
    (prefix / "pfx").mkdir(parents=True)
    manifest = _manifest(tmp_path, prefix)

    with pytest.raises(OperationError, match="Proton prefix"):
        create_attach_script(manifest, tmp_path / "attach")
