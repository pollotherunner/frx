from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..constants import APP_DISPLAY_NAME, APP_VERSION, ICON_PATH
from .pages.about_page import AboutPage
from .pages.doctor_page import DoctorPage
from .pages.install_page import InstallPage
from .pages.maintenance_page import MaintenancePage
from .widgets import LogoLabel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_DISPLAY_NAME)
        if ICON_PATH.is_file():
            self.setWindowIcon(QIcon(str(ICON_PATH)))
        self.resize(1280, 860)
        self.setMinimumSize(1120, 740)

        root = QWidget()
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._build_sidebar())

        self.pages = QStackedWidget()
        self.install_page = InstallPage()
        self.maintenance_page = MaintenancePage()
        self.doctor_page = DoctorPage()
        self.about_page = AboutPage()
        for page in (
            self.install_page,
            self.maintenance_page,
            self.doctor_page,
            self.about_page,
        ):
            self.pages.addWidget(page)
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)

        self.nav_group.idClicked.connect(self.set_page_index)
        self.nav_buttons[0].setChecked(True)
        self.pages.setCurrentIndex(0)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(238)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 18)
        layout.setSpacing(10)

        logo = LogoLabel(195)
        layout.addWidget(logo)
        label = QLabel("LSPDFR INSTALLER")
        label.setObjectName("SidebarHint")
        layout.addWidget(label)
        layout.addSpacing(18)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons: list[QPushButton] = []
        for index, text in enumerate(("Install", "Maintenance", "Doctor", "About")):
            nav = QPushButton(text)
            nav.setObjectName("Nav")
            nav.setCheckable(True)
            nav.setCursor(Qt.PointingHandCursor)
            self.nav_group.addButton(nav, index)
            self.nav_buttons.append(nav)
            layout.addWidget(nav)

        layout.addStretch(1)

        footer = QLabel(f"FRX {APP_VERSION}")
        footer.setObjectName("Tiny")
        layout.addWidget(footer)
        note = QLabel("Does not manage Proton/Wine.\nYou provide the paths.")
        note.setObjectName("Tiny")
        note.setWordWrap(True)
        layout.addWidget(note)
        return sidebar

    def set_page_index(self, index: int) -> None:
        if 0 <= index < self.pages.count():
            self.pages.setCurrentIndex(index)
            self.nav_buttons[index].setChecked(True)

    def set_page(self, name: str) -> None:
        mapping = {
            "install": 0,
            "maintenance": 1,
            "doctor": 2,
            "about": 3,
        }
        self.set_page_index(mapping.get(name.lower(), 0))
