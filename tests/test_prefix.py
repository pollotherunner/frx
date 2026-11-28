from __future__ import annotations

from pathlib import Path

from frx.core.prefix import resolve_prefix


def _make_prefix(root: Path, *, nested: bool = False) -> Path:
    prefix = root / "pfx" if nested else root
    windows = prefix / "drive_c/windows"
    (windows / "syswow64").mkdir(parents=True)
    (windows / "system32").mkdir(parents=True)
    (windows / "system32/msvcr100.dll").write_bytes(b"vc")
    (windows / "syswow64/msvcr100.dll").write_bytes(b"vc")
    (prefix / "system.reg").write_text(
        "[Software\\\\Wow6432Node\\\\Microsoft\\\\Windows NT\\\\CurrentVersion]\n"
        '"ProductName"="Windows 10 Pro"\n'
    )
    (prefix / "version").write_text("11.0-100\n")
    return prefix


def test_resolve_prefix(tmp_path: Path) -> None:
    prefix = _make_prefix(tmp_path)
    info = resolve_prefix(prefix)
    assert not info.error
    assert info.path == prefix
    assert info.arch == "win64"
    assert info.vcrun2010
    assert info.windows_version == "Windows 10 Pro"
    assert info.proton_version == "11.0-100"


def test_resolve_nested_pfx(tmp_path: Path) -> None:
    _make_prefix(tmp_path, nested=True)
    info = resolve_prefix(tmp_path)
    assert not info.error
    assert info.path == tmp_path / "pfx"


def test_missing_prefix(tmp_path: Path) -> None:
    info = resolve_prefix(tmp_path / "nope")
    assert info.error
