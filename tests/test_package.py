from __future__ import annotations

import json
import zipfile
from pathlib import Path

from frx.core.manifest import load_manifest
from frx.core.payload import apply_uninstall, inspect_package, install_package, plan_uninstall


def _make_zip(path: Path) -> None:
    files = {
        "RAGEPluginHook.exe": b"rph",
        "plugins/LSPD First Response.dll": b"lspdfr",
        "lspdfr/lspdfr.ini": b"[Main]\n",
        "lspdfr/data/agency.xml": b"<agencies/>",
        "lspdfr/data/custom/readme.txt": b"custom",
        "lspdfr/audio/scanner/test.wav": b"audio",
    }
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)


def test_inspect_install_and_uninstall(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    zip_path = tmp_path / "lspdfr_049_9695_Manual_Install.zip"
    _make_zip(zip_path)
    package = inspect_package(zip_path)
    assert package.required_ok
    assert package.version == "0.4.9"
    assert package.build == "9695"

    game = tmp_path / "game"
    game.mkdir()
    prefix = tmp_path / "prefix"
    prefix.mkdir()
    report = install_package(game, package, prefix, "wine")
    assert report.installed == 9
    assert (game / "RAGEPluginHook.exe").read_bytes() == b"rph"
    assert (game / "plugins/LSPD First Response.dll").read_bytes() == b"lspdfr"
    assert (game / "plugins/LSPDFR/ScannerFix.dll").is_file()
    assert (game / "plugins/LSPDFR/ScannerFix.pdb").is_file()
    assert (game / "plugins/LSPDFR/0Harmony.dll").is_file()
    assert (game / "RagePluginHook.ini").is_file()
    assert (game / "startup.rphs").is_file()
    assert (game / "commandline.txt").is_file()
    assert (game / "lspdfr/.frx-manifest.json").is_file()

    manifest = load_manifest(game)
    assert manifest is not None
    assert len(manifest.files) == 9

    plan = plan_uninstall(manifest, keep_user_data=True, remove_rph=False)
    kinds = {entry.path: entry.kind for entry in plan.entries}
    assert kinds["RAGEPluginHook.exe"] == "keep"
    assert kinds["lspdfr/lspdfr.ini"] == "keep"
    assert kinds["lspdfr/data/agency.xml"] == "remove"
    assert kinds["plugins/LSPD First Response.dll"] == "remove"
    assert kinds["plugins/LSPDFR/ScannerFix.dll"] == "keep"
    assert kinds["plugins/LSPDFR/0Harmony.dll"] == "keep"

    result = apply_uninstall(manifest, plan)
    assert result.removed >= 2
    assert (game / "RAGEPluginHook.exe").is_file()
    assert (game / "lspdfr/lspdfr.ini").is_file()
    assert (game / "plugins/LSPDFR/ScannerFix.dll").is_file()
    assert (game / "plugins/LSPDFR/0Harmony.dll").is_file()
    assert not (game / "plugins/LSPD First Response.dll").exists()
    assert not (game / "lspdfr/data/agency.xml").exists()
    assert not (game / "lspdfr/.frx-manifest.json").exists()

    # The app-data manifest is removed too.
    assert load_manifest(game) is None

    # Trash keeps the removed files.
    assert any(result.trash_dir.rglob("LSPD First Response.dll"))


def test_user_data_matching_is_case_insensitive() -> None:
    from frx.core.payload import _is_user_data

    assert _is_user_data("Plugins/LSPDFR/ScannerFix.dll")
    assert _is_user_data("lspdfr/keys.ini")
    assert not _is_user_data("plugins/LSPD First Response.dll")


def test_zip_traversal_is_rejected(tmp_path: Path) -> None:
    zip_path = tmp_path / "bad.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.writestr("../evil.txt", b"nope")
    info = inspect_package(zip_path)
    assert info.error


def test_manifest_json_is_human_readable(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    zip_path = tmp_path / "lspdfr_049_9695_Manual_Install.zip"
    _make_zip(zip_path)
    package = inspect_package(zip_path)
    game = tmp_path / "game"
    game.mkdir()
    report = install_package(game, package, tmp_path / "prefix", "wine")
    data = json.loads((game / "lspdfr/.frx-manifest.json").read_text())
    assert data["package_build"] == "9695"
    assert data["files"]
