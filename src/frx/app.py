from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication, QStyleFactory

from .constants import APP_DISPLAY_NAME, APP_VERSION
from .ui.main_window import MainWindow
from .ui.theme import QSS


def _font_family() -> str:
    families = set(QFontDatabase.families())
    for candidate in ("Inter", "Noto Sans", "DejaVu Sans", "Liberation Sans"):
        if candidate in families:
            return candidate
    return "Sans Serif"


def _make_app() -> QApplication:
    app = QApplication(sys.argv)
    QCoreApplication.setOrganizationName("frx")
    QCoreApplication.setApplicationName("frx")
    QCoreApplication.setApplicationVersion(APP_VERSION)
    app.setApplicationDisplayName(APP_DISPLAY_NAME)

    app.setStyle(QStyleFactory.create("Fusion"))
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#EEF3F8"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#1F2937"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#F8FAFC"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#1F2937"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#334155"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#2563EB"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#1F2937"))
    app.setPalette(palette)
    app.setStyleSheet(QSS)

    font = QFont(_font_family(), 10)
    app.setFont(font)
    return app


def _headless_check(args: argparse.Namespace) -> int:
    from .core.doctor import build_checks
    from .core.game import inspect_game
    from .core.payload import inspect_package
    from .core.prefix import resolve_prefix

    if not args.game or not args.prefix or not args.zip:
        print("Use --game, --prefix, and --zip for --check mode.", file=sys.stderr)
        return 2
    game = inspect_game(Path(args.game))
    prefix = resolve_prefix(Path(args.prefix))
    package = inspect_package(Path(args.zip))
    checks = build_checks(game, prefix, package, args.wine or None)
    for check in checks:
        print(f"[{check.status.upper():5}] {check.title}: {check.detail}")
    return 1 if any(check.status == "error" for check in checks) else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="frx", description=APP_DISPLAY_NAME)
    parser.add_argument("--version", action="version", version=f"FRX {APP_VERSION}")
    parser.add_argument("--check", action="store_true", help="diagnostics without the GUI")
    parser.add_argument("--game", help="GTA V folder")
    parser.add_argument("--prefix", help="Wine/Proton prefix folder")
    parser.add_argument("--zip", help="LSPDFR Manual_Install zip")
    parser.add_argument("--wine", help="Wine/Proton binary")
    parser.add_argument("--smoke", help="render the window to a PNG and exit")
    parser.add_argument(
        "--page",
        choices=["setup", "installer"],
        default="setup",
        help="start page",
    )
    args = parser.parse_args(argv)

    if args.check:
        return _headless_check(args)

    if args.smoke:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    app = _make_app()
    window = MainWindow()
    window.set_page(args.page)
    window.show()
    if args.smoke:
        app.processEvents()
        window.grab().save(args.smoke)
        app.processEvents()
        return 0
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
