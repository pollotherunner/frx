from __future__ import annotations

from pathlib import Path

from frx.core.manifest import load_installed_manifest, save_manifest
from frx.core.models import Manifest


def _manifest(tmp_path: Path) -> Manifest:
    game = tmp_path / "game"
    game.mkdir()
    (game / "RAGEPluginHook.exe").write_bytes(b"rph")
    plugins = game / "Plugins"
    plugins.mkdir()
    (plugins / "LSPD First Response.dll").write_bytes(b"lspdfr")
    return Manifest(
        app_version="0.1.3",
        package_version="0.4.9",
        package_build="9695",
        package_sha256="x",
        game_dir=str(game),
        prefix_dir=str(tmp_path / "prefix"),
        zip_path=str(tmp_path / "lspdfr.zip"),
        wine_bin=None,
        installed_at="2026-11-29T00:00:00",
    )


def test_load_installed_manifest_requires_core_files(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    manifest = _manifest(tmp_path)
    save_manifest(manifest)

    assert load_installed_manifest(Path(manifest.game_dir)) is not None

    (Path(manifest.game_dir) / "RAGEPluginHook.exe").unlink()
    assert load_installed_manifest(Path(manifest.game_dir)) is None


def test_load_installed_manifest_requires_lspdfr_plugin(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    manifest = _manifest(tmp_path)
    save_manifest(manifest)
    (Path(manifest.game_dir) / "Plugins" / "LSPD First Response.dll").unlink()

    assert load_installed_manifest(Path(manifest.game_dir)) is None
