"""
Cryptora Glassmorphism Theme & Stylesheet
-----------------------------------------
Provides a modern frosted-glass dark aesthetic optimized for laptop and desktop displays.
"""

GLASS_STYLESHEET = """
QMainWindow, QDialog {
    background-color: #070B14;
    color: #E2E8F0;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

QLabel {
    color: #E2E8F0;
    background: transparent;
}

QLabel#MutedLabel {
    color: #94A3B8;
    font-size: 12px;
}

QLabel#SectionTitle {
    color: #F8FAFC;
    font-size: 14px;
    font-weight: 600;
    letter-spacing: 0.3px;
}

QLabel#BrandTitle {
    color: #F8FAFC;
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 0.5px;
}

QLabel#BrandBadge {
    color: #22D3EE;
    background-color: rgba(34, 211, 238, 0.10);
    border: 1px solid rgba(34, 211, 238, 0.28);
    border-radius: 10px;
    padding: 3px 10px;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1px;
}

/* Frosted Glass Cards */
QFrame#GlassSidebar {
    background-color: rgba(15, 23, 42, 0.78);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 18px;
}

QFrame#GlassCard {
    background-color: rgba(17, 25, 40, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 16px;
}

QFrame#DropZone {
    background-color: rgba(15, 23, 42, 0.55);
    border: 1.5px dashed rgba(34, 211, 238, 0.38);
    border-radius: 14px;
}

QFrame#DropZone[dragActive="true"] {
    background-color: rgba(34, 211, 238, 0.12);
    border: 1.5px dashed #22D3EE;
}

QFrame#SpecCard {
    background-color: rgba(15, 23, 42, 0.52);
    border: 1px solid rgba(255, 255, 255, 0.07);
    border-radius: 12px;
}

/* Inputs */
QLineEdit {
    background-color: rgba(9, 13, 22, 0.78);
    color: #F1F5F9;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
    padding: 9px 12px;
    font-size: 13px;
    selection-background-color: #0891B2;
}

QLineEdit:focus {
    border: 1px solid #22D3EE;
    background-color: rgba(9, 13, 22, 0.92);
}

QLineEdit:disabled {
    color: #64748B;
    background-color: rgba(9, 13, 22, 0.45);
}

QSpinBox {
    background-color: rgba(9, 13, 22, 0.85);
    color: #F1F5F9;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 8px;
    padding: 6px 10px;
    min-width: 130px;
}

QSpinBox:focus {
    border: 1px solid #22D3EE;
}

/* Buttons */
QPushButton {
    background-color: rgba(255, 255, 255, 0.07);
    color: #E2E8F0;
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 10px;
    padding: 8px 16px;
    font-weight: 600;
    font-size: 13px;
}

QPushButton:hover {
    background-color: rgba(255, 255, 255, 0.13);
    border: 1px solid rgba(255, 255, 255, 0.22);
}

QPushButton:pressed {
    background-color: rgba(255, 255, 255, 0.05);
}

QPushButton:disabled {
    color: #475569;
    background-color: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.05);
}

/* Mode Toggle Buttons in Sidebar */
QPushButton#ModeButton {
    text-align: left;
    padding: 11px 14px;
    border-radius: 12px;
    font-size: 13px;
    font-weight: 600;
    background-color: transparent;
    border: 1px solid transparent;
    color: #94A3B8;
}

QPushButton#ModeButton:hover {
    background-color: rgba(255, 255, 255, 0.06);
    color: #F1F5F9;
}

QPushButton#ModeButton:checked {
    background-color: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 rgba(34, 211, 238, 0.22),
        stop:1 rgba(99, 102, 241, 0.22)
    );
    border: 1px solid rgba(34, 211, 238, 0.45);
    color: #F8FAFC;
}

/* Primary Encrypt / Decrypt CTA */
QPushButton#PrimaryEncrypt {
    background-color: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #06B6D4,
        stop:1 #3B82F6
    );
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-radius: 12px;
    padding: 11px 22px;
    font-size: 14px;
    font-weight: 700;
}

QPushButton#PrimaryEncrypt:hover {
    background-color: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #22D3EE,
        stop:1 #60A5FA
    );
}

QPushButton#PrimaryDecrypt {
    background-color: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #6366F1,
        stop:1 #8B5CF6
    );
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-radius: 12px;
    padding: 11px 22px;
    font-size: 14px;
    font-weight: 700;
}

QPushButton#PrimaryDecrypt:hover {
    background-color: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #818CF8,
        stop:1 #A78BFA
    );
}

QPushButton#DangerButton {
    background-color: rgba(244, 63, 94, 0.16);
    color: #FDA4AF;
    border: 1px solid rgba(244, 63, 94, 0.35);
    border-radius: 12px;
    padding: 11px 18px;
}

QPushButton#DangerButton:hover {
    background-color: rgba(244, 63, 94, 0.28);
}

/* Progress Bar */
QProgressBar {
    background-color: rgba(9, 13, 22, 0.85);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 8px;
    height: 14px;
    text-align: center;
    color: #F8FAFC;
    font-size: 11px;
    font-weight: 600;
}

QProgressBar::chunk {
    border-radius: 7px;
    background-color: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 #22D3EE,
        stop:1 #6366F1
    );
}

/* Console */
QTextEdit#ConsoleLog {
    background-color: rgba(6, 10, 18, 0.85);
    color: #CBD5E1;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 12px;
    padding: 10px;
    font-family: "Cascadia Code", "Consolas", "Courier New", monospace;
    font-size: 12px;
}

/* Scrollbar */
QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 4px 0;
}

QScrollBar::handle:vertical {
    background: rgba(148, 163, 184, 0.30);
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: rgba(148, 163, 184, 0.50);
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""
