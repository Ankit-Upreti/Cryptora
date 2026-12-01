"""
Cryptora Background Workers
---------------------------
Decouples cryptographic I/O from the PySide6 GUI thread using QObject + QThread
so the interface remains responsive even on multi-gigabyte files.
"""

from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from crypto_engine import decrypt_file_gcm, encrypt_file_gcm


class WorkerSignals(QObject):
    progress = Signal(int)         # 0..100
    status = Signal(str)           # short status text
    log = Signal(str)              # log line
    finished = Signal(bool, str, str)  # success, message, output_path


class CryptoWorker(QObject):
    """Worker executed inside a dedicated QThread for encrypt/decrypt tasks."""

    def __init__(
        self,
        mode: str,
        input_path: str,
        output_path: str,
        password: str,
        iterations: int,
        chunk_size: int,
    ) -> None:
        super().__init__()
        self.mode = mode  # "encrypt" or "decrypt"
        self.input_path = input_path
        self.output_path = output_path
        self.password = password
        self.iterations = iterations
        self.chunk_size = chunk_size
        self.signals = WorkerSignals()
        self._cancel_event = threading.Event()
        self._last_pct = -1

    def cancel(self) -> None:
        """Request cooperative cancellation of the running operation."""
        self._cancel_event.set()

    def _is_cancelled(self) -> bool:
        return self._cancel_event.is_set()

    def run(self) -> None:
        """Execute the cryptographic task and emit progress/completion signals."""
        def on_progress(done: int, total: int) -> None:
            pct = int((done / total) * 100) if total > 0 else 100
            pct = max(0, min(100, pct))
            if pct != self._last_pct:
                self._last_pct = pct
                self.signals.progress.emit(pct)

        def on_log(message: str) -> None:
            self.signals.log.emit(message)
            if "Deriving" in message or "Re-deriving" in message:
                self.signals.status.emit("Deriving key...")
            elif "Streaming" in message or "Decrypting" in message:
                self.signals.status.emit(
                    "Encrypting..." if self.mode == "encrypt" else "Decrypting..."
                )

        if self.mode == "encrypt":
            ok, err = encrypt_file_gcm(
                input_path=self.input_path,
                output_path=self.output_path,
                password=self.password,
                iterations=self.iterations,
                chunk_size=self.chunk_size,
                progress_callback=on_progress,
                log_callback=on_log,
                cancel_check=self._is_cancelled,
            )
            action_word = "Encrypted"
        else:
            ok, err = decrypt_file_gcm(
                input_path=self.input_path,
                output_path=self.output_path,
                password=self.password,
                iterations=self.iterations,
                chunk_size=self.chunk_size,
                progress_callback=on_progress,
                log_callback=on_log,
                cancel_check=self._is_cancelled,
            )
            action_word = "Decrypted"

        # Clear reference to plaintext password string on the worker instance
        self.password = ""

        if ok:
            self.signals.progress.emit(100)
            self.signals.finished.emit(
                True,
                f"{action_word} successfully: {Path(self.output_path).name}",
                self.output_path,
            )
        else:
            self.signals.finished.emit(False, err or "Operation failed.", "")
