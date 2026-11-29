from __future__ import annotations

import os
from dataclasses import replace
from pathlib import Path

from frx.core.models import GameInfo, PackageInfo, PrefixInfo

if "QT_QPA_PLATFORM" not in os.environ:
    os.environ["QT_QPA_PLATFORM"] = "offscreen"


def _qt_app():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _result():
    from frx.ui.pages.setup_page import SetupResult

    game = GameInfo(
        path=Path("/game"),
        edition="legacy",
        platform="epic",
        build=3889,
        compatible=True,
        writable=True,
    )
    prefix = PrefixInfo(
        input_path=Path("/prefix"),
        path=Path("/prefix"),
        arch="win64",
        dotnet="4.8",
        vcrun2010=True,
        windows_version="Windows 10",
    )
    package = PackageInfo(
        path=Path("/lspdfr.zip"),
        version="0.4.9",
        build="9695",
        required_ok=True,
    )
    return SetupResult(
        game=game,
        prefix=prefix,
        package=package,
        game_dir=game.path,
        prefix_dir=prefix.path,
        wine="/wine",
    )


def _window():
    _qt_app()
    from frx.ui.main_window import MainWindow

    return MainWindow()


def test_fresh_install_goes_to_installer_page() -> None:
    window = _window()

    window._show_result(_result())

    assert window.pages.currentIndex() == 1
    assert window.dots._current == 1


def test_successful_install_goes_to_attach_page() -> None:
    window = _window()
    result = _result()
    window._show_result(result)

    window.installer.installed.emit(object())

    assert window.pages.currentIndex() == 2
    assert window.dots._current == 2
    assert result.installed is True


def test_already_installed_result_goes_to_attach_page() -> None:
    window = _window()

    window._show_result(replace(_result(), installed=True))

    assert window.pages.currentIndex() == 2
    assert window.dots._current == 2
