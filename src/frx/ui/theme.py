from __future__ import annotations

QSS = """
* {
    outline: none;
}
QWidget {
    color: #E8F0FB;
    font-size: 13px;
}
QMainWindow {
    background: #0B1220;
}
QFrame#Sidebar {
    background: #080E19;
    border-right: 1px solid #142238;
}
QLabel#Brand {
    color: #E8F0FB;
    font-size: 18px;
    font-weight: 800;
    letter-spacing: 1px;
}
QLabel#SidebarHint {
    color: #627896;
    font-size: 11px;
}
QPushButton#Nav {
    text-align: left;
    padding: 11px 16px;
    border: 1px solid transparent;
    border-radius: 8px;
    color: #92A7C4;
    font-weight: 600;
    background: transparent;
}
QPushButton#Nav:hover {
    background: #0E192A;
    color: #E8F0FB;
}
QPushButton#Nav:checked {
    background: #10213A;
    color: #73B0FF;
    border: 1px solid #1C3A63;
}
QFrame#Card {
    background: #0F1A2B;
    border: 1px solid #1C2D46;
    border-radius: 14px;
}
QLabel#PageTitle {
    font-size: 26px;
    font-weight: 800;
    color: #F2F7FF;
}
QLabel#PageSubtitle {
    color: #8EA3BF;
    font-size: 13px;
}
QLabel#SectionTitle {
    font-size: 15px;
    font-weight: 700;
    color: #DDE9F9;
}
QLabel#FieldLabel {
    color: #AFC2DB;
    font-size: 12px;
    font-weight: 600;
}
QLabel#Muted {
    color: #7E94B0;
    font-size: 12px;
}
QLabel#Tiny {
    color: #627896;
    font-size: 11px;
}
QLabel#Chip {
    background: #10213A;
    border: 1px solid #1D3A62;
    border-radius: 10px;
    padding: 4px 10px;
    color: #8CC0FF;
    font-size: 11px;
    font-weight: 600;
}
QLineEdit {
    background: #0A1322;
    border: 1px solid #22344F;
    border-radius: 8px;
    padding: 10px 12px;
    color: #E8F0FB;
    selection-background-color: #1F73F6;
}
QLineEdit:focus {
    border: 1px solid #2F7DF6;
}
QLineEdit:disabled {
    color: #637896;
}
QPushButton {
    border-radius: 8px;
    padding: 10px 16px;
    font-weight: 600;
}
QPushButton[variant="primary"] {
    background: #1F73F6;
    color: #FFFFFF;
    border: 1px solid #1F73F6;
}
QPushButton[variant="primary"]:hover {
    background: #3C86FF;
    border-color: #3C86FF;
}
QPushButton[variant="primary"]:disabled {
    background: #172538;
    color: #5C708A;
    border-color: #1C2D46;
}
QPushButton[variant="secondary"] {
    background: #0C1727;
    color: #CFE0F5;
    border: 1px solid #263B59;
}
QPushButton[variant="secondary"]:hover {
    background: #122138;
    border-color: #36547C;
}
QPushButton[variant="secondary"]:disabled {
    color: #53677F;
    border-color: #18273D;
}
QPushButton[variant="danger"] {
    background: #3A1420;
    color: #FF8C97;
    border: 1px solid #6B2433;
}
QPushButton[variant="danger"]:hover {
    background: #4A1928;
    border-color: #9C3145;
}
QPushButton[variant="danger"]:disabled {
    background: #1C1620;
    color: #75515A;
    border-color: #3A2028;
}
QPushButton#Browse {
    background: #0C1727;
    color: #AFC2DB;
    border: 1px solid #263B59;
    padding: 9px 14px;
}
QPushButton#Browse:hover {
    background: #122138;
    border-color: #36547C;
}
QFrame#CheckRow {
    background: #0C1626;
    border: 1px solid #182A43;
    border-radius: 10px;
}
QFrame#CheckRow:hover {
    border-color: #284261;
}
QLabel#StatusOk {
    color: #38D39F;
    font-weight: 700;
}
QLabel#StatusWarn {
    color: #F5B041;
    font-weight: 700;
}
QLabel#StatusError {
    color: #FF6B7A;
    font-weight: 700;
}
QLabel#StatusInfo {
    color: #6FB2FF;
    font-weight: 700;
}
QPlainTextEdit#Log {
    background: #070D17;
    border: 1px solid #1B2B44;
    border-radius: 10px;
    color: #A9C0DC;
    font-family: "JetBrains Mono", "Fira Code", "DejaVu Sans Mono", monospace;
    font-size: 11px;
    padding: 10px;
}
QProgressBar {
    background: #0A1322;
    border: 1px solid #1E3350;
    border-radius: 6px;
    height: 10px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk {
    background: #2F7DF6;
    border-radius: 5px;
}
QCheckBox {
    color: #CFE0F5;
    spacing: 9px;
}
QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 4px;
    border: 1px solid #2B4264;
    background: #0A1322;
}
QCheckBox::indicator:checked {
    background: #1F73F6;
    border-color: #1F73F6;
}
QCheckBox::indicator:hover {
    border-color: #4C86D9;
}
QScrollArea {
    border: none;
    background: transparent;
}
QScrollArea > QWidget > QWidget {
    background: transparent;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px 0 4px 0;
}
QScrollBar::handle:vertical {
    background: #243A57;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #31506F;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QToolTip {
    background: #0F1A2B;
    color: #E8F0FB;
    border: 1px solid #2B4264;
    padding: 6px;
}
QMessageBox {
    background: #0F1A2B;
}
QMessageBox QLabel {
    color: #E8F0FB;
}
QDialog {
    background: #0F1A2B;
}
"""
