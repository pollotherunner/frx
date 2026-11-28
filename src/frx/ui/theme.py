from __future__ import annotations

# Light, clean theme. The main window paints the LSPDFR background image behind
# these widgets; content sits on translucent white cards so the photos stay
# visible without hurting readability.
QSS = """
* {
    outline: none;
}
QWidget {
    color: #1F2937;
    font-size: 13px;
}
QMainWindow {
    background: #EEF3F8;
}
QStackedWidget {
    background: transparent;
}
QWidget#BottomBar {
    background: transparent;
}
QFrame#Card {
    background: rgba(255, 255, 255, 242);
    border: 1px solid rgba(226, 232, 240, 242);
    border-radius: 16px;
}
QFrame#InfoRow {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}
QFrame#InfoRow:hover {
    border-color: #CBD5E1;
}
QLabel#PageTitle {
    font-size: 24px;
    font-weight: 800;
    color: #0F172A;
}
QLabel#PageSubtitle {
    color: #64748B;
    font-size: 12px;
}
QLabel#SectionTitle {
    font-size: 14px;
    font-weight: 700;
    color: #0F172A;
}
QLabel#FieldLabel {
    color: #334155;
    font-size: 12px;
    font-weight: 600;
}
QLabel#Muted {
    color: #64748B;
    font-size: 12px;
}
QLabel#Tiny {
    color: #94A3B8;
    font-size: 11px;
}
QLabel#StatusPill {
    background: rgba(255, 255, 255, 235);
    border: 1px solid rgba(226, 232, 240, 235);
    border-radius: 9px;
    padding: 5px 12px;
    color: #475569;
    font-size: 12px;
}
QLabel#StatusPill[tone="ok"] {
    color: #059669;
    font-weight: 600;
}
QLabel#StatusPill[tone="warn"] {
    color: #D97706;
    font-weight: 600;
}
QLabel#StatusPill[tone="error"] {
    color: #DC2626;
    font-weight: 600;
}
QLabel#StatusOk {
    color: #059669;
    font-weight: 600;
}
QLabel#StatusWarn {
    color: #D97706;
    font-weight: 600;
}
QLabel#StatusError {
    color: #DC2626;
    font-weight: 600;
}
QLineEdit {
    background: #FFFFFF;
    border: 1px solid #D8E0EA;
    border-radius: 8px;
    padding: 9px 12px;
    color: #0F172A;
    selection-background-color: #2563EB;
    selection-color: #FFFFFF;
}
QLineEdit:focus {
    border: 1px solid #2563EB;
}
QLineEdit:disabled {
    background: #F1F5F9;
    color: #94A3B8;
}
QPushButton {
    border-radius: 8px;
    padding: 9px 16px;
    font-weight: 600;
}
QPushButton[variant="primary"] {
    background: #2563EB;
    color: #FFFFFF;
    border: 1px solid #2563EB;
}
QPushButton[variant="primary"]:hover {
    background: #1D4ED8;
    border-color: #1D4ED8;
}
QPushButton[variant="primary"]:disabled {
    background: #E2E8F0;
    color: #475569;
    border-color: #E2E8F0;
}
QPushButton[variant="secondary"] {
    background: #FFFFFF;
    color: #1F2937;
    border: 1px solid #D8E0EA;
}
QPushButton[variant="secondary"]:hover {
    background: #F1F5F9;
    border-color: #CBD5E1;
}
QPushButton[variant="secondary"]:disabled {
    color: #64748B;
    background: #F8FAFC;
    border-color: #E2E8F0;
}
QPushButton[variant="danger"] {
    background: #DC2626;
    color: #FFFFFF;
    border: 1px solid #DC2626;
}
QPushButton[variant="danger"]:hover {
    background: #B91C1C;
    border-color: #B91C1C;
}
QPushButton[variant="danger"]:disabled {
    background: #FEE2E2;
    color: #B91C1C;
    border-color: #FECACA;
}
QPushButton#Browse {
    background: #F8FAFC;
    color: #1F2937;
    border: 1px solid #D8E0EA;
    padding: 8px 13px;
}
QPushButton#Browse:hover {
    background: #F1F5F9;
    border-color: #CBD5E1;
}
QPushButton#Gear {
    background: rgba(255, 255, 255, 240);
    border: 1px solid #D8E0EA;
    border-radius: 17px;
    color: #475569;
    font-size: 17px;
    padding: 0;
}
QPushButton#Gear:hover {
    background: #F1F5F9;
    border-color: #CBD5E1;
}
QProgressBar {
    background: #E8EEF5;
    border: 1px solid #D8E0EA;
    border-radius: 6px;
    height: 10px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk {
    background: #2563EB;
    border-radius: 5px;
}
QCheckBox {
    color: #334155;
    spacing: 9px;
}
QCheckBox::indicator {
    width: 17px;
    height: 17px;
    border-radius: 4px;
    border: 1px solid #CBD5E1;
    background: #FFFFFF;
}
QCheckBox::indicator:checked {
    background: #2563EB;
    border-color: #2563EB;
}
QCheckBox::indicator:hover {
    border-color: #94A3B8;
}
QCheckBox:disabled {
    color: #64748B;
}
QCheckBox::indicator:disabled {
    background: #F1F5F9;
    border-color: #E2E8F0;
}
QCheckBox::indicator:checked:disabled {
    background: #BFDBFE;
    border-color: #BFDBFE;
}
QPlainTextEdit#Log {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    color: #475569;
    font-family: "JetBrains Mono", "Fira Code", "DejaVu Sans Mono", monospace;
    font-size: 11px;
    padding: 8px;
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
    width: 9px;
    margin: 2px 0;
}
QScrollBar::handle:vertical {
    background: #CBD5E1;
    border-radius: 4px;
    min-height: 28px;
}
QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QToolTip {
    background: #FFFFFF;
    color: #1F2937;
    border: 1px solid #D8E0EA;
    padding: 6px;
}
QDialog {
    background: #FFFFFF;
}
QMessageBox {
    background: #FFFFFF;
}
QMessageBox QLabel {
    color: #1F2937;
}
QMessageBox QPushButton {
    background: #FFFFFF;
    color: #1F2937;
    border: 1px solid #D8E0EA;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
}
QMessageBox QPushButton:hover {
    background: #F1F5F9;
}
QFileDialog {
    background: #FFFFFF;
}
QFileDialog QLabel {
    color: #334155;
}
QFileDialog QLineEdit {
    background: #FFFFFF;
    border: 1px solid #D8E0EA;
    border-radius: 7px;
    padding: 6px 9px;
    color: #0F172A;
}
QFileDialog QListView, QFileDialog QTreeView {
    background: #FFFFFF;
    color: #1F2937;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
}
QFileDialog QListView::item:selected, QFileDialog QTreeView::item:selected {
    background: #DBEAFE;
    color: #1E3A8A;
}
QFileDialog QHeaderView::section {
    background: #F8FAFC;
    color: #64748B;
    border: none;
    padding: 4px 6px;
}
QFileDialog QComboBox {
    background: #FFFFFF;
    border: 1px solid #D8E0EA;
    border-radius: 6px;
    padding: 4px 8px;
    color: #1F2937;
}
QFileDialog QToolButton {
    background: transparent;
    border: none;
    padding: 4px;
}
QFileDialog QToolButton:hover {
    background: #F1F5F9;
    border-radius: 4px;
}
QFileDialog QPushButton {
    background: #FFFFFF;
    color: #1F2937;
    border: 1px solid #D8E0EA;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
}
QFileDialog QPushButton:hover {
    background: #F1F5F9;
}
"""
