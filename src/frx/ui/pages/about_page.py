from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QWidget

from ...constants import APP_DISPLAY_NAME, APP_REPO, APP_VERSION, LOGO_PATH
from ..widgets import Card, Page, page_header


class AboutPage(Page):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.body.addWidget(
            page_header(
                "About FRX",
                "LSPDFR installer and maintenance tool for GTA V Legacy on Linux.",
            )
        )

        logo_card = Card()
        logo = QLabel()
        pixmap = QPixmap(str(LOGO_PATH))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToWidth(500, Qt.SmoothTransformation))
        logo.setAlignment(Qt.AlignCenter)
        logo_card.layout.addWidget(logo)
        self.body.addWidget(logo_card)

        text_card = Card("What it does")
        text = QLabel(
            "<p>FRX installs <b>LSPDFR 0.4.9 (Build 9695)</b> into "
            "<b>GTA V Legacy</b> and prepares the Wine/Proton prefix with "
            "<b>.NET Framework</b>, <b>VC++ 2010</b>, and the RAGE Plugin Hook "
            "configuration.</p>"
            "<p>It also bundles and installs <b>FRX ScannerFix</b>, an LSPDFR "
            "plugin that makes the native scanner reuse one DirectSound device "
            "instead of leaking a Wine audio thread per sound.</p>"
            "<p>It does <b>not</b> manage Proton/Wine, create prefixes, install "
            "GTA V, or touch Heroic, Steam, or Lutris. You provide the paths and "
            "the Wine/Proton you already use.</p>"
            "<p>The installer writes a manifest with hashes and backups, enabling "
            "safe uninstall (repair is planned). The prefix and .NET are never deleted "
            "by the uninstaller.</p>"
        )
        text.setWordWrap(True)
        text.setTextFormat(Qt.RichText)
        text_card.layout.addWidget(text)
        self.body.addWidget(text_card)

        info_card = Card("Information")
        info = QLabel(
            f"<p><b>{APP_DISPLAY_NAME}</b><br>Version {APP_VERSION}<br>"
            f"Repository: <a href=\"{APP_REPO}\">{APP_REPO}</a></p>"
            "<p><b>Disclaimer:</b> not affiliated with Rockstar Games, Take-Two, "
            "G17 Media, or LCPDFR.com. FRX does not distribute LSPDFR, RAGE Plugin "
            "Hook, or any game files. FRX bundles its own ScannerFix plugin and "
            "Harmony (MIT). Download the manual zip from the official LCPDFR.com "
            "page.</p>"
            "<p>Use it in <b>story mode</b> only. Do not enter GTA Online with mods.</p>"
        )
        info.setWordWrap(True)
        info.setTextFormat(Qt.RichText)
        info.setOpenExternalLinks(True)
        info_card.layout.addWidget(info)
        self.body.addWidget(info_card)
        self.body.addStretch(1)
