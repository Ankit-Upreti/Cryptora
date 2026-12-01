"""
Cryptora Dialogs (Settings & About)
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from crypto_engine import DEFAULT_CHUNK_SIZE, DEFAULT_PBKDF2_ITERATIONS
from theme import GLASS_STYLESHEET


class SettingsDialog(QDialog):
    """Configure PBKDF2 iteration count and streaming chunk size."""

    def __init__(self, parent, iterations: int, chunk_kb: int) -> None:
        super().__init__(parent)
        self.setWindowTitle("Cryptora Settings")
        self.setModal(True)
        self.setMinimumWidth(420)
        self.setStyleSheet(GLASS_STYLESHEET)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        header = QLabel("Cryptographic Parameters")
        header.setObjectName("SectionTitle")
        root.addWidget(header)

        desc = QLabel(
            "Both encryption and decryption must use the same PBKDF2 iteration count. "
            "600,000 iterations is recommended by OWASP for HMAC-SHA256."
        )
        desc.setObjectName("MutedLabel")
        desc.setWordWrap(True)
        root.addWidget(desc)

        card = QFrame()
        card.setObjectName("GlassCard")
        form = QFormLayout(card)
        form.setContentsMargins(16, 16, 16, 16)
        form.setSpacing(12)

        self.iters_spin = QSpinBox()
        self.iters_spin.setRange(10_000, 2_000_000)
        self.iters_spin.setSingleStep(50_000)
        self.iters_spin.setValue(iterations)
        form.addRow("PBKDF2 Iterations:", self.iters_spin)

        self.chunk_spin = QSpinBox()
        self.chunk_spin.setRange(4, 16 * 1024)
        self.chunk_spin.setSingleStep(16)
        self.chunk_spin.setValue(chunk_kb)
        form.addRow("Stream Chunk Size (KB):", self.chunk_spin)

        root.addWidget(card)

        btn_row = QHBoxLayout()
        reset_btn = QPushButton("Reset Defaults")
        reset_btn.clicked.connect(self._reset_defaults)
        btn_row.addWidget(reset_btn)
        btn_row.addStretch()

        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        btn_row.addWidget(box)
        root.addLayout(btn_row)

    def _reset_defaults(self) -> None:
        self.iters_spin.setValue(DEFAULT_PBKDF2_ITERATIONS)
        self.chunk_spin.setValue(DEFAULT_CHUNK_SIZE // 1024)

    def values(self) -> tuple[int, int]:
        return self.iters_spin.value(), self.chunk_spin.value()


class AboutDialog(QDialog):
    """Displays Cryptora branding, architecture summary, and license."""

    def __init__(self, parent, logo_path: Path) -> None:
        super().__init__(parent)
        self.setWindowTitle("About Cryptora")
        self.setModal(True)
        self.setMinimumWidth(460)
        self.setStyleSheet(GLASS_STYLESHEET)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 20)
        root.setSpacing(14)

        top = QHBoxLayout()
        top.setSpacing(16)

        logo_lbl = QLabel()
        if logo_path.exists():
            pix = QPixmap(str(logo_path)).scaled(
                72, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            logo_lbl.setPixmap(pix)
        top.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(4)
        name_lbl = QLabel("Cryptora")
        name_lbl.setObjectName("BrandTitle")
        ver_lbl = QLabel("Version 1.0.0  •  Offline Local File Vault")
        ver_lbl.setObjectName("MutedLabel")
        title_col.addWidget(name_lbl)
        title_col.addWidget(ver_lbl)
        top.addLayout(title_col)
        top.addStretch()
        root.addLayout(top)

        info_card = QFrame()
        info_card.setObjectName("GlassCard")
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(16, 14, 16, 14)
        info_layout.setSpacing(8)

        specs = QLabel(
            "<b>Cipher:</b> AES-256-GCM (128-bit Authentication Tag)<br>"
            "<b>Key Derivation:</b> PBKDF2-HMAC-SHA256 (600,000 iterations, 16-byte Salt)<br>"
            "<b>Streaming:</b> 64 KB Chunked I/O via QThread Workers<br>"
            "<b>Privacy:</b> 100% Offline — Zero Cloud Dependency<br><br>"
            "<b>Author:</b> Ankit Upreti (B.Tech Mini Project, 2026)<br>"
            "<b>License:</b> MIT License"
        )
        specs.setWordWrap(True)
        specs.setTextFormat(Qt.RichText)
        info_layout.addWidget(specs)
        root.addWidget(info_card)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        root.addWidget(close_btn, alignment=Qt.AlignRight)
