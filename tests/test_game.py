from __future__ import annotations

from pathlib import Path

from frx.core.game import _version_from_versioninfo_txt, inspect_game


def test_missing_folder(tmp_path: Path) -> None:
    info = inspect_game(tmp_path / "missing")
    assert info.error
    assert info.edition == "unknown"


def test_legacy_folder_without_pe(tmp_path: Path) -> None:
    (tmp_path / "GTA5.exe").write_bytes(b"not a real PE")
    (tmp_path / "versioninfo.txt").write_text("GTA5.exe 1.0.3889.0 ABC\n")
    info = inspect_game(tmp_path)
    assert info.edition == "legacy"
    assert info.build == 3889
    assert info.compatible
    assert not info.error


def test_enhanced_folder_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "GTA5_Enhanced.exe").write_bytes(b"not a real PE")
    info = inspect_game(tmp_path)
    assert info.edition == "enhanced"
    assert not info.compatible
    assert info.warnings


def test_versioninfo_fallback(tmp_path: Path) -> None:
    (tmp_path / "versioninfo.txt").write_text(
        "GTA5.exe 1.0.3889.0 677E\nPlayGTAV.exe 1.0.0.112 ABC\n"
    )
    assert _version_from_versioninfo_txt(tmp_path / "versioninfo.txt") == (1, 0, 3889, 0)


def test_epic_platform_detection(tmp_path: Path) -> None:
    (tmp_path / "GTA5.exe").write_bytes(b"not a real PE")
    (tmp_path / "EOSSDK-Win64-Shipping.dll").write_bytes(b"epic")
    (tmp_path / "versioninfo.txt").write_text("GTA5.exe 1.0.3889.0 ABC\n")
    info = inspect_game(tmp_path)
    assert info.platform == "epic"
