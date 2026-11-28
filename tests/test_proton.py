from __future__ import annotations

from pathlib import Path

from frx.core.proton import inspect_proton
from frx.core.models import CheckResult
from frx.ui.pages.setup_page import blocking_checks


def _fake_proton(
    tmp_path: Path,
    name: str,
    version_text: str | None = None,
) -> Path:
    root = tmp_path / name
    wine = root / "files" / "bin" / "wine"
    wine.parent.mkdir(parents=True)
    wine.write_text("")
    if version_text is not None:
        (root / "version").write_text(version_text + "\n")
    return wine


def test_inspect_ge_proton_reads_version_file(tmp_path: Path) -> None:
    wine = _fake_proton(
        tmp_path,
        "GE-Proton-latest",
        "1795427215 GE-Proton11-14",
    )

    info = inspect_proton(str(wine))

    assert info.is_ge is True
    assert info.version == "GE-Proton11-14"
    assert info.error is None


def test_inspect_ge_proton_falls_back_to_folder_name(tmp_path: Path) -> None:
    wine = _fake_proton(tmp_path, "GE-Proton10-34")

    info = inspect_proton(str(wine))

    assert info.is_ge is True
    assert info.version == "GE-Proton10-34"


def test_inspect_non_ge_proton_is_rejected(tmp_path: Path) -> None:
    wine = _fake_proton(tmp_path, "Proton - Experimental", "1720000000 proton_9.0")

    info = inspect_proton(str(wine))

    assert info.is_ge is False
    assert info.version == "Proton - Experimental"
    assert "not a GE-Proton" in (info.error or "")


def test_inspect_system_wine_is_rejected(tmp_path: Path) -> None:
    wine = tmp_path / "wine"
    wine.write_text("")

    info = inspect_proton(str(wine))

    assert info.is_ge is False
    assert info.version is None
    assert info.error == (
        "The selected binary is not inside a GE-Proton installation."
    )


def test_blocking_checks_hides_ok_and_nonblocking_rows() -> None:
    checks = [
        CheckResult("game", "GTA V Legacy", "Compatible.", "ok"),
        CheckResult("zip", "LSPDFR package", "Missing files.", "error"),
        CheckResult("running", "Game running", "Close GTA V.", "warn"),
        CheckResult("proton", "Proton GE", "Untested version.", "warn"),
        CheckResult("dotnet", ".NET Framework", "Not detected.", "warn"),
        CheckResult("prefix", "Prefix", "OK.", "ok"),
    ]

    assert [check.key for check in blocking_checks(checks)] == [
        "zip",
        "running",
    ]
    assert [
        check.key for check in blocking_checks(checks, include_installable=True)
    ] == ["zip", "running", "dotnet"]
