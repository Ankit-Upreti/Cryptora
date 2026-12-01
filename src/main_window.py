"""
Cryptora Main Window
--------------------
Modern glassmorphism desktop interface for offline AES-256-GCM file encryption
and decryption, optimized for laptop and PC displays.
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QBrush, QColor, QDragEnterEvent, QDropEvent, QIcon, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from crypto_engine import (
    DEFAULT_CHUNK_SIZE,
    DEFAULT_PBKDF2_ITERATIONS,
    ENCRYPTED_EXTENSION,
    evaluate_password_strength,
)
from theme import GLASS_STYLESHEET
from ui_dialogs import AboutDialog, SettingsDialog
from workers import CryptoWorker


def _resource_path(relative: str) -> Path:
    """Resolve resource path both in source tree and PyInstaller bundles."""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / relative
    return Path(__file__).resolve().parent.parent / relative


def _format_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            return f"{size:.1f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024.0
    return f"{num_bytes} B"


class AmbientCanvas(QWidget):
    """Root background canvas painting subtle cyan & indigo ambient glows behind glass cards."""

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Deep obsidian base
        painter.fillRect(self.rect(), QColor("#070B14"))

        # Top-left cyan glow
        g1 = QRadialGradient(self.width() * 0.12, self.height() * 0.14, self.width() * 0.45)
        g1.setColorAt(0.0, QColor(34, 211, 238, 36))
        g1.setColorAt(1.0, QColor(7, 11, 20, 0))
        painter.fillRect(self.rect(), QBrush(g1))

        # Bottom-right electric-indigo glow
        g2 = QRadialGradient(self.width() * 0.88, self.height() * 0.85, self.width() * 0.50)
        g2.setColorAt(0.0, QColor(99, 102, 241, 40))
        g2.setColorAt(1.0, QColor(7, 11, 20, 0))
        painter.fillRect(self.rect(), QBrush(g2))


class DropZoneFrame(QFrame):
    """Frosted drop target accepting drag-and-drop file selection."""

    fileDropped = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        self.setProperty("dragActive", False)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and urls[0].isLocalFile() and os.path.isfile(urls[0].toLocalFile()):
                event.acceptProposedAction()
                self._set_drag_active(True)
                return
        event.ignore()

    def dragLeaveEvent(self, event) -> None:
        self._set_drag_active(False)

    def dropEvent(self, event: QDropEvent) -> None:
        self._set_drag_active(False)
        urls = event.mimeData().urls()
        if urls and urls[0].isLocalFile():
            path = urls[0].toLocalFile()
            if os.path.isfile(path):
                self.fileDropped.emit(path)
                event.acceptProposedAction()
                return
        event.ignore()

    def _set_drag_active(self, active: bool) -> None:
        self.setProperty("dragActive", active)
        self.style().unpolish(self)
        self.style().polish(self)


class CryptoraWindow(QMainWindow):
    """Main desktop application window for Cryptora."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Cryptora — Secure Local File Vault")
        self.resize(1040, 680)
        self.setMinimumSize(860, 580)
        self.setStyleSheet(GLASS_STYLESHEET)

        self.logo_png = _resource_path("resources/cryptora_logo.png")
        self.logo_ico = _resource_path("resources/cryptora.ico")
        if self.logo_ico.exists():
            self.setWindowIcon(QIcon(str(self.logo_ico)))
        elif self.logo_png.exists():
            self.setWindowIcon(QIcon(str(self.logo_png)))

        # Runtime state
        self.mode = "encrypt"
        self.pbkdf2_iters = DEFAULT_PBKDF2_ITERATIONS
        self.chunk_size = DEFAULT_CHUNK_SIZE
        self._thread: Optional[QThread] = None
        self._worker: Optional[CryptoWorker] = None
        self._last_output_path: str = ""

        self._build_ui()
        self._apply_mode_ui()
        self.log("Cryptora initialized. Ready for offline AES-256-GCM encryption & decryption.")

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        canvas = AmbientCanvas()
        self.setCentralWidget(canvas)

        main_layout = QHBoxLayout(canvas)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(16)

        main_layout.addWidget(self._build_sidebar())
        main_layout.addWidget(self._build_workspace(), 1)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("GlassSidebar")
        sidebar.setFixedWidth(265)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 20, 18, 18)
        layout.setSpacing(12)

        # Brand header
        brand_row = QHBoxLayout()
        brand_row.setSpacing(12)
        logo_lbl = QLabel()
        if self.logo_png.exists():
            pix = QPixmap(str(self.logo_png)).scaled(
                44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            logo_lbl.setPixmap(pix)
        brand_row.addWidget(logo_lbl)

        brand_text = QVBoxLayout()
        brand_text.setSpacing(2)
        title = QLabel("Cryptora")
        title.setObjectName("BrandTitle")
        sub = QLabel("Local File Vault")
        sub.setObjectName("MutedLabel")
        brand_text.addWidget(title)
        brand_text.addWidget(sub)
        brand_row.addLayout(brand_text)
        brand_row.addStretch()
        layout.addLayout(brand_row)

        badge = QLabel("100% OFFLINE • AES-256-GCM")
        badge.setObjectName("BrandBadge")
        badge.setAlignment(Qt.AlignCenter)
        layout.addWidget(badge)

        layout.addSpacing(8)

        mode_lbl = QLabel("OPERATION MODE")
        mode_lbl.setObjectName("MutedLabel")
        layout.addWidget(mode_lbl)

        self.encrypt_mode_btn = QPushButton("  Encrypt File")
        self.encrypt_mode_btn.setObjectName("ModeButton")
        self.encrypt_mode_btn.setCheckable(True)
        self.encrypt_mode_btn.setChecked(True)
        self.encrypt_mode_btn.clicked.connect(lambda: self.set_mode("encrypt"))
        layout.addWidget(self.encrypt_mode_btn)

        self.decrypt_mode_btn = QPushButton("  Decrypt File (.cryptora)")
        self.decrypt_mode_btn.setObjectName("ModeButton")
        self.decrypt_mode_btn.setCheckable(True)
        self.decrypt_mode_btn.clicked.connect(lambda: self.set_mode("decrypt"))
        layout.addWidget(self.decrypt_mode_btn)

        layout.addSpacing(8)

        # Security specs card
        spec_card = QFrame()
        spec_card.setObjectName("SpecCard")
        spec_layout = QVBoxLayout(spec_card)
        spec_layout.setContentsMargins(14, 12, 14, 12)
        spec_layout.setSpacing(6)

        spec_title = QLabel("Security Profile")
        spec_title.setObjectName("SectionTitle")
        spec_layout.addWidget(spec_title)

        self.spec_details = QLabel()
        self.spec_details.setObjectName("MutedLabel")
        self.spec_details.setWordWrap(True)
        self._refresh_spec_label()
        spec_layout.addWidget(self.spec_details)
        layout.addWidget(spec_card)

        layout.addStretch()

        self.settings_btn = QPushButton("Settings")
        self.settings_btn.clicked.connect(self.open_settings)
        layout.addWidget(self.settings_btn)

        self.about_btn = QPushButton("About Cryptora")
        self.about_btn.clicked.connect(self.show_about)
        layout.addWidget(self.about_btn)

        return sidebar

    def _build_workspace(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        # 1. File Selection & Drop Zone Card
        file_card = QFrame()
        file_card.setObjectName("GlassCard")
        file_layout = QVBoxLayout(file_card)
        file_layout.setContentsMargins(18, 16, 18, 16)
        file_layout.setSpacing(10)

        file_header = QHBoxLayout()
        self.file_section_title = QLabel("1. Select Source File")
        self.file_section_title.setObjectName("SectionTitle")
        file_header.addWidget(self.file_section_title)
        file_header.addStretch()
        self.file_meta_label = QLabel("No file selected")
        self.file_meta_label.setObjectName("MutedLabel")
        file_header.addWidget(self.file_meta_label)
        file_layout.addLayout(file_header)

        self.drop_zone = DropZoneFrame()
        self.drop_zone.fileDropped.connect(self.set_input_file)
        dz_layout = QHBoxLayout(self.drop_zone)
        dz_layout.setContentsMargins(14, 12, 14, 12)
        dz_layout.setSpacing(10)

        self.file_entry = QLineEdit()
        self.file_entry.setPlaceholderText("Drag & drop a file here, or click Browse...")
        self.file_entry.textChanged.connect(self._on_input_path_changed)
        dz_layout.addWidget(self.file_entry, 1)

        self.browse_btn = QPushButton("Browse")
        self.browse_btn.clicked.connect(self.browse_file)
        dz_layout.addWidget(self.browse_btn)

        self.clear_file_btn = QPushButton("Clear")
        self.clear_file_btn.clicked.connect(self._clear_files)
        dz_layout.addWidget(self.clear_file_btn)
        file_layout.addWidget(self.drop_zone)

        # Output path row
        out_row = QHBoxLayout()
        out_row.setSpacing(10)
        out_lbl = QLabel("Output:")
        out_lbl.setObjectName("MutedLabel")
        out_row.addWidget(out_lbl)

        self.output_entry = QLineEdit()
        self.output_entry.setPlaceholderText("Output file path will be generated automatically...")
        out_row.addWidget(self.output_entry, 1)

        self.browse_out_btn = QPushButton("Save As...")
        self.browse_out_btn.clicked.connect(self.browse_output_file)
        out_row.addWidget(self.browse_out_btn)
        file_layout.addLayout(out_row)

        layout.addWidget(file_card)

        # 2. Master Password Card
        pw_card = QFrame()
        pw_card.setObjectName("GlassCard")
        pw_layout = QVBoxLayout(pw_card)
        pw_layout.setContentsMargins(18, 16, 18, 16)
        pw_layout.setSpacing(10)

        pw_header = QHBoxLayout()
        pw_title = QLabel("2. Master Password")
        pw_title.setObjectName("SectionTitle")
        pw_header.addWidget(pw_title)
        pw_header.addStretch()
        self.strength_label = QLabel("Strength: Empty")
        self.strength_label.setObjectName("MutedLabel")
        pw_header.addWidget(self.strength_label)
        pw_layout.addLayout(pw_header)

        pw_row = QHBoxLayout()
        pw_row.setSpacing(10)
        self.pw_entry = QLineEdit()
        self.pw_entry.setEchoMode(QLineEdit.Password)
        self.pw_entry.setPlaceholderText("Enter a strong master password...")
        self.pw_entry.textChanged.connect(self._update_password_strength)
        pw_row.addWidget(self.pw_entry, 1)

        self.confirm_pw_entry = QLineEdit()
        self.confirm_pw_entry.setEchoMode(QLineEdit.Password)
        self.confirm_pw_entry.setPlaceholderText("Confirm master password...")
        pw_row.addWidget(self.confirm_pw_entry, 1)

        self.show_pw_btn = QPushButton("Show")
        self.show_pw_btn.setCheckable(True)
        self.show_pw_btn.toggled.connect(self._toggle_password_visibility)
        pw_row.addWidget(self.show_pw_btn)
        pw_layout.addLayout(pw_row)

        self.strength_bar = QProgressBar()
        self.strength_bar.setRange(0, 100)
        self.strength_bar.setValue(0)
        self.strength_bar.setTextVisible(False)
        self.strength_bar.setFixedHeight(6)
        pw_layout.addWidget(self.strength_bar)

        layout.addWidget(pw_card)

        # 3. Action & Progress Card
        action_card = QFrame()
        action_card.setObjectName("GlassCard")
        action_layout = QVBoxLayout(action_card)
        action_layout.setContentsMargins(18, 14, 18, 14)
        action_layout.setSpacing(10)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.run_btn = QPushButton("Encrypt File")
        self.run_btn.setObjectName("PrimaryEncrypt")
        self.run_btn.clicked.connect(self.start_operation)
        btn_row.addWidget(self.run_btn)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("DangerButton")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_operation)
        btn_row.addWidget(self.cancel_btn)

        self.open_folder_btn = QPushButton("Open Output Folder")
        self.open_folder_btn.setEnabled(False)
        self.open_folder_btn.clicked.connect(self.open_output_folder)
        btn_row.addWidget(self.open_folder_btn)

        btn_row.addStretch()

        self.status_label = QLabel("Idle")
        self.status_label.setObjectName("MutedLabel")
        btn_row.addWidget(self.status_label)
        action_layout.addLayout(btn_row)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setFormat("%p%")
        action_layout.addWidget(self.progress)

        layout.addWidget(action_card)

        # 4. Activity Console Card
        console_card = QFrame()
        console_card.setObjectName("GlassCard")
        console_layout = QVBoxLayout(console_card)
        console_layout.setContentsMargins(18, 14, 18, 14)
        console_layout.setSpacing(8)

        console_header = QHBoxLayout()
        c_title = QLabel("Activity Console")
        c_title.setObjectName("SectionTitle")
        console_header.addWidget(c_title)
        console_header.addStretch()

        clear_log_btn = QPushButton("Clear Log")
        clear_log_btn.clicked.connect(lambda: self.console.clear())
        console_header.addWidget(clear_log_btn)
        console_layout.addLayout(console_header)

        self.console = QTextEdit()
        self.console.setObjectName("ConsoleLog")
        self.console.setReadOnly(True)
        self.console.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        console_layout.addWidget(self.console)

        layout.addWidget(console_card, 1)
        return container

    # ------------------------------------------------------------------
    # Mode & State Helpers
    # ------------------------------------------------------------------
    def set_mode(self, mode: str) -> None:
        if self._is_busy():
            return
        self.mode = mode
        self._apply_mode_ui()
        self._suggest_output_path(self.file_entry.text().strip())

    def _apply_mode_ui(self) -> None:
        is_enc = self.mode == "encrypt"
        self.encrypt_mode_btn.setChecked(is_enc)
        self.decrypt_mode_btn.setChecked(not is_enc)

        if is_enc:
            self.file_section_title.setText("1. Select File to Encrypt")
            self.confirm_pw_entry.setVisible(True)
            self.strength_bar.setVisible(True)
            self.strength_label.setVisible(True)
            self.run_btn.setText("Encrypt File")
            self.run_btn.setObjectName("PrimaryEncrypt")
        else:
            self.file_section_title.setText("1. Select Encrypted Container (.cryptora)")
            self.confirm_pw_entry.setVisible(False)
            self.strength_bar.setVisible(False)
            self.strength_label.setVisible(False)
            self.run_btn.setText("Decrypt File")
            self.run_btn.setObjectName("PrimaryDecrypt")

        self.run_btn.style().unpolish(self.run_btn)
        self.run_btn.style().polish(self.run_btn)

    def _refresh_spec_label(self) -> None:
        self.spec_details.setText(
            f"• Cipher: AES-256-GCM\n"
            f"• KDF: PBKDF2-HMAC-SHA256\n"
            f"• Iterations: {self.pbkdf2_iters:,}\n"
            f"• Chunk Size: {self.chunk_size // 1024} KB\n"
            f"• Auth Tag: 128-bit GCM"
        )

    def _update_password_strength(self, password: str) -> None:
        label, score, color = evaluate_password_strength(password)
        self.strength_label.setText(f"Strength: {label}")
        self.strength_label.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: 600;")
        self.strength_bar.setValue(score)
        self.strength_bar.setStyleSheet(
            f"QProgressBar {{ background-color: rgba(9, 13, 22, 0.85); border-radius: 3px; border: none; }}"
            f"QProgressBar::chunk {{ background-color: {color}; border-radius: 3px; }}"
        )

    def _toggle_password_visibility(self, checked: bool) -> None:
        echo = QLineEdit.Normal if checked else QLineEdit.Password
        self.pw_entry.setEchoMode(echo)
        self.confirm_pw_entry.setEchoMode(echo)
        self.show_pw_btn.setText("Hide" if checked else "Show")

    # ------------------------------------------------------------------
    # File Selection
    # ------------------------------------------------------------------
    def browse_file(self) -> None:
        filt = (
            "Cryptora Containers (*.cryptora);;All Files (*)"
            if self.mode == "decrypt"
            else "All Files (*)"
        )
        path, _ = QFileDialog.getOpenFileName(
            self, "Select File", os.path.expanduser("~"), filt
        )
        if path:
            self.set_input_file(path)

    def browse_output_file(self) -> None:
        default_dir = self.output_entry.text().strip() or os.path.expanduser("~")
        path, _ = QFileDialog.getSaveFileName(self, "Save Output As", default_dir)
        if path:
            self.output_entry.setText(path)

    def set_input_file(self, path: str) -> None:
        if path.lower().endswith(ENCRYPTED_EXTENSION) and self.mode != "decrypt":
            self.set_mode("decrypt")
            self.log("Detected .cryptora container — switched to Decrypt mode.")
        elif not path.lower().endswith(ENCRYPTED_EXTENSION) and self.mode != "encrypt":
            self.set_mode("encrypt")
            self.log("Detected standard file — switched to Encrypt mode.")

        self.file_entry.setText(path)
        self.log(f"Selected file: {path}")

    def _on_input_path_changed(self, text: str) -> None:
        path = text.strip()
        if path and os.path.isfile(path):
            size_str = _format_size(os.path.getsize(path))
            self.file_meta_label.setText(f"{Path(path).name}  ({size_str})")
            self._suggest_output_path(path)
        else:
            self.file_meta_label.setText("No file selected")

    def _suggest_output_path(self, input_path: str) -> None:
        if not input_path:
            self.output_entry.clear()
            return
        if self.mode == "encrypt":
            self.output_entry.setText(f"{input_path}{ENCRYPTED_EXTENSION}")
        else:
            if input_path.lower().endswith(ENCRYPTED_EXTENSION):
                restored = input_path[: -len(ENCRYPTED_EXTENSION)]
                if os.path.exists(restored):
                    p = Path(restored)
                    restored = str(p.with_name(f"{p.stem}_decrypted{p.suffix}"))
                self.output_entry.setText(restored)
            else:
                self.output_entry.setText(f"{input_path}_decrypted")

    def _clear_files(self) -> None:
        if self._is_busy():
            return
        self.file_entry.clear()
        self.output_entry.clear()
        self.file_meta_label.setText("No file selected")

    # ------------------------------------------------------------------
    # Cryptographic Execution
    # ------------------------------------------------------------------
    def _is_busy(self) -> bool:
        return self._thread is not None and self._thread.isRunning()

    def start_operation(self) -> None:
        if self._is_busy():
            QMessageBox.information(self, "Busy", "An operation is already in progress.")
            return

        infile = self.file_entry.text().strip()
        outfile = self.output_entry.text().strip()
        password = self.pw_entry.text()

        if not infile or not os.path.isfile(infile):
            QMessageBox.warning(self, "Missing File", "Please select a valid source file.")
            return
        if not outfile:
            QMessageBox.warning(self, "Missing Output", "Please specify an output file path.")
            return
        if not password:
            QMessageBox.warning(self, "Missing Password", "Please enter a master password.")
            return

        if self.mode == "encrypt":
            confirm = self.confirm_pw_entry.text()
            if password != confirm:
                QMessageBox.warning(
                    self,
                    "Password Mismatch",
                    "Master password and confirmation do not match.",
                )
                return

        if os.path.abspath(infile) == os.path.abspath(outfile):
            QMessageBox.warning(
                self,
                "Invalid Output Path",
                "Output path cannot be identical to the source file.",
            )
            return

        if os.path.exists(outfile):
            reply = QMessageBox.question(
                self,
                "Overwrite File?",
                f"The output file already exists:\n{outfile}\n\nOverwrite it?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return

        self._set_busy_ui(True)
        self.progress.setValue(0)
        self.status_label.setText("Starting...")

        self._thread = QThread(self)
        self._worker = CryptoWorker(
            mode=self.mode,
            input_path=infile,
            output_path=outfile,
            password=password,
            iterations=self.pbkdf2_iters,
            chunk_size=self.chunk_size,
        )
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.signals.progress.connect(self.progress.setValue)
        self._worker.signals.status.connect(self.status_label.setText)
        self._worker.signals.log.connect(self.log)
        self._worker.signals.finished.connect(self._on_finished)
        self._worker.signals.finished.connect(self._thread.quit)
        self._thread.finished.connect(self._cleanup_worker)

        self._thread.start()

    def cancel_operation(self) -> None:
        if self._worker and self._is_busy():
            self.log("Cancelling operation...")
            self.status_label.setText("Cancelling...")
            self._worker.cancel()
            self.cancel_btn.setEnabled(False)

    def _on_finished(self, success: bool, message: str, output_path: str) -> None:
        self._set_busy_ui(False)
        if success:
            self._last_output_path = output_path
            self.open_folder_btn.setEnabled(True)
            self.status_label.setText("Completed")
            self.pw_entry.clear()
            self.confirm_pw_entry.clear()
            QMessageBox.information(self, "Cryptora", message)
        else:
            self.status_label.setText("Failed")
            self.progress.setValue(0)
            QMessageBox.critical(self, "Cryptora Error", message)

    def _cleanup_worker(self) -> None:
        if self._worker:
            self._worker.deleteLater()
            self._worker = None
        if self._thread:
            self._thread.deleteLater()
            self._thread = None

    def _set_busy_ui(self, busy: bool) -> None:
        self.run_btn.setEnabled(not busy)
        self.cancel_btn.setEnabled(busy)
        self.browse_btn.setEnabled(not busy)
        self.browse_out_btn.setEnabled(not busy)
        self.clear_file_btn.setEnabled(not busy)
        self.encrypt_mode_btn.setEnabled(not busy)
        self.decrypt_mode_btn.setEnabled(not busy)
        self.settings_btn.setEnabled(not busy)
        self.file_entry.setEnabled(not busy)
        self.output_entry.setEnabled(not busy)
        self.pw_entry.setEnabled(not busy)
        self.confirm_pw_entry.setEnabled(not busy)

    # ------------------------------------------------------------------
    # Dialogs & Utilities
    # ------------------------------------------------------------------
    def open_settings(self) -> None:
        dlg = SettingsDialog(self, self.pbkdf2_iters, self.chunk_size // 1024)
        if dlg.exec():
            iters, chunk_kb = dlg.values()
            self.pbkdf2_iters = iters
            self.chunk_size = chunk_kb * 1024
            self._refresh_spec_label()
            self.log(f"Settings updated: PBKDF2={iters:,}, Chunk={chunk_kb} KB")

    def show_about(self) -> None:
        dlg = AboutDialog(self, self.logo_png)
        dlg.exec()

    def open_output_folder(self) -> None:
        if not self._last_output_path:
            return
        folder = str(Path(self._last_output_path).parent)
        if sys.platform == "win32":
            os.startfile(folder)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])

    def log(self, message: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.console.append(f"[{stamp}] {message}")
        sb = self.console.verticalScrollBar()
        sb.setValue(sb.maximum())

    def closeEvent(self, event) -> None:
        if self._is_busy():
            reply = QMessageBox.question(
                self,
                "Operation Running",
                "An encryption/decryption task is still running. Cancel and exit?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                event.ignore()
                return
            if self._worker:
                self._worker.cancel()
            if self._thread:
                self._thread.quit()
                self._thread.wait(2000)
        event.accept()
