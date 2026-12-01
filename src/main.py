#!/usr/bin/env python3
"""
Cryptora — Secure Local File Encryption & Management Desktop Application
Entry point for the PySide6 desktop application.
"""

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

# Ensure src directory is on sys.path when launched from project root
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from main_window import CryptoraWindow


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Cryptora")
    app.setOrganizationName("Cryptora")
    app.setFont(QFont("Segoe UI", 10))

    window = CryptoraWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
