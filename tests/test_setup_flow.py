from __future__ import annotations

import os
from pathlib import Path

from frx.core.models import CheckResult, GameInfo, PackageInfo, PrefixInfo

if "QT_QPA_PLATFORM" not in os.environ:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"


def _qt_app():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


GAME = GameInfo(
    path=Path("/game"),
    edition="legacy",
    platform="epic",
    build=3889,
    compatible=True,
    writable=True,
)
PREFIX = PrefixInfo(
    input_path=Path("/prefix"),
    path=Path("/prefix"),
    arch="win64",
    proton_version="GE-Proton11-14",
    dotnet="4.8",
    vcrun2010=True,
    windows_version="Windows 10 (10.0.19045)",
)
PACKAGE = PackageInfo(
    path=Path("/lspdfr.zip"),
    version="0.4.9",
    build="9695",
    required_ok=True,
)
BASE_CHECKS = [
    CheckResult("game", "GTA V Legacy", "OK", "ok"),
    CheckResult("prefix", "Prefix", "OK", "ok"),
    CheckResult("zip", "LSPDFR package", "OK", "ok"),
]


def _page():
    _qt_app()
    from frx.ui.pages.setup_page import SetupPage

    page = SetupPage()
    page.game.set_value("/game")
    page.prefix.set_value("/prefix")
    page.zip.set_value("/lspdfr.zip")
    return page


def _run_verify(page, monkeypatch, proton: CheckResult):
    calls: list[tuple[str, list[CheckResult]]] = []

    def fake_dialog(name: str):
        class Dialog:
            def __init__(self, parent, items):
                calls.append((name, items))
                self.installed = True

            def exec(self):
                return 0

        return Dialog

    monkeypatch.setattr(
        "frx.ui.pages.setup_page.inspect_inputs",
        lambda *args, **kwargs: (GAME, PREFIX, PACKAGE, [*BASE_CHECKS, proton]),
    )
    for name in ("IssuesDialog", "NoticeDialog", "PrereqDialog"):
        monkeypatch.setattr(f"frx.ui.pages.setup_page.{name}", fake_dialog(name))

    return page.verify(), calls


def test_non_ge_proton_blocks_installation(monkeypatch) -> None:
    page = _page()
    proton = CheckResult("proton", "Proton GE", "Not a GE-Proton build.", "error")

    verify, calls = _run_verify(page, monkeypatch, proton)

    assert verify is False
    assert page.is_ready is False
    assert calls[0][0] == "IssuesDialog"
    assert [(check.key, check.status) for check in calls[0][1]] == [
        ("proton", "error")
    ]


def test_untested_ge_proton_warns_but_continues(monkeypatch) -> None:
    page = _page()
    proton = CheckResult("proton", "Proton GE", "GE-Proton10-34 detected.", "warn")

    verify, calls = _run_verify(page, monkeypatch, proton)

    assert verify is True
    assert page.is_ready is True
    assert calls[0][0] == "NoticeDialog"
    assert [check.key for check in calls[0][1]] == ["proton"]


def test_tested_ge_proton_has_no_popup(monkeypatch) -> None:
    page = _page()
    proton = CheckResult("proton", "Proton GE", "GE-Proton11-14.", "ok")

    verify, calls = _run_verify(page, monkeypatch, proton)

    assert verify is True
    assert page.is_ready is True
    assert calls == []
