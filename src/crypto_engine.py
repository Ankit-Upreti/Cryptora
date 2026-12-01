"""
Cryptora Cryptographic Engine
-----------------------------
Implements offline authenticated file encryption and decryption using:
- AES-256-GCM (Authenticated Encryption with Associated Data)
- PBKDF2-HMAC-SHA256 (600,000 iterations default)
- 64 KB chunked streaming for low-memory handling of large files
- Secure temporary-file staging and best-effort key buffer wiping

Encrypted Container Binary Layout (.cryptora):
    [ Salt (16 B) | IV / Nonce (12 B) | Ciphertext (Variable) | Auth Tag (16 B) ]
"""

from __future__ import annotations

import os
import secrets
from typing import Callable, Optional, Tuple

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

DEFAULT_PBKDF2_ITERATIONS = 600_000
DEFAULT_CHUNK_SIZE = 64 * 1024  # 64 KB
SALT_SIZE = 16
IV_SIZE = 12
TAG_SIZE = 16
HEADER_SIZE = SALT_SIZE + IV_SIZE
MIN_ENCRYPTED_SIZE = HEADER_SIZE + TAG_SIZE
ENCRYPTED_EXTENSION = ".cryptora"

ProgressCallback = Optional[Callable[[int, int], None]]
LogCallback = Optional[Callable[[str], None]]
CancelCheck = Optional[Callable[[], bool]]


def _wipe_bytearray(buf: Optional[bytearray]) -> None:
    """Best-effort zeroing of a mutable bytearray holding sensitive key material."""
    if buf is None:
        return
    for i in range(len(buf)):
        buf[i] = 0


def derive_key(password: str, salt: bytes, iterations: int = DEFAULT_PBKDF2_ITERATIONS) -> bytearray:
    """Derive a 256-bit (32-byte) key from the master password using PBKDF2-HMAC-SHA256."""
    pw_bytes = bytearray(password.encode("utf-8"))
    try:
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=iterations,
        )
        derived = kdf.derive(bytes(pw_bytes))
        return bytearray(derived)
    finally:
        _wipe_bytearray(pw_bytes)


def encrypt_file_gcm(
    input_path: str,
    output_path: str,
    password: str,
    iterations: int = DEFAULT_PBKDF2_ITERATIONS,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    progress_callback: ProgressCallback = None,
    log_callback: LogCallback = None,
    cancel_check: CancelCheck = None,
) -> Tuple[bool, Optional[str]]:
    """
    Encrypt `input_path` to `output_path` using AES-256-GCM with chunked streaming.

    Returns (True, None) on success or (False, error_message) on failure.
    """
    tmp_path = f"{output_path}.tmp"
    key_buf: Optional[bytearray] = None

    try:
        if not os.path.isfile(input_path):
            return False, "Source file does not exist."

        filesize = os.path.getsize(input_path)
        salt = secrets.token_bytes(SALT_SIZE)
        iv = secrets.token_bytes(IV_SIZE)

        if log_callback:
            log_callback(f"Deriving 256-bit key via PBKDF2-HMAC-SHA256 ({iterations:,} iterations)...")

        key_buf = derive_key(password, salt, iterations)
        cipher = Cipher(algorithms.AES(bytes(key_buf)), modes.GCM(iv))
        encryptor = cipher.encryptor()

        if log_callback:
            log_callback(f"Streaming encryption in {chunk_size // 1024} KB chunks...")

        bytes_processed = 0
        with open(input_path, "rb") as fin, open(tmp_path, "wb") as fout:
            fout.write(salt)
            fout.write(iv)

            while True:
                if cancel_check and cancel_check():
                    raise InterruptedError("Operation cancelled by user.")

                chunk = fin.read(chunk_size)
                if not chunk:
                    break

                encrypted_chunk = encryptor.update(chunk)
                if encrypted_chunk:
                    fout.write(encrypted_chunk)

                bytes_processed += len(chunk)
                if progress_callback:
                    progress_callback(bytes_processed, filesize)

            final_bytes = encryptor.finalize()
            if final_bytes:
                fout.write(final_bytes)

            fout.write(encryptor.tag)

        os.replace(tmp_path, output_path)
        if progress_callback and filesize == 0:
            progress_callback(1, 1)

        if log_callback:
            log_callback(f"Encryption complete -> {output_path}")
        return True, None

    except InterruptedError as exc:
        _cleanup_file(tmp_path)
        msg = str(exc)
        if log_callback:
            log_callback(msg)
        return False, msg
    except Exception as exc:
        _cleanup_file(tmp_path)
        msg = f"Encryption error: {exc}"
        if log_callback:
            log_callback(msg)
        return False, msg
    finally:
        _wipe_bytearray(key_buf)


def decrypt_file_gcm(
    input_path: str,
    output_path: str,
    password: str,
    iterations: int = DEFAULT_PBKDF2_ITERATIONS,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    progress_callback: ProgressCallback = None,
    log_callback: LogCallback = None,
    cancel_check: CancelCheck = None,
) -> Tuple[bool, Optional[str]]:
    """
    Decrypt a `.cryptora` container at `input_path` to `output_path`.

    Writes to a temporary file and promotes it to `output_path` only after
    verifying the 128-bit GCM authentication tag.
    """
    tmp_path = f"{output_path}.tmp"
    key_buf: Optional[bytearray] = None

    try:
        if not os.path.isfile(input_path):
            return False, "Encrypted file does not exist."

        total_size = os.path.getsize(input_path)
        if total_size < MIN_ENCRYPTED_SIZE:
            msg = "Invalid container: file is smaller than the minimum Cryptora header + tag size."
            if log_callback:
                log_callback(msg)
            return False, msg

        ciphertext_len = total_size - HEADER_SIZE - TAG_SIZE

        with open(input_path, "rb") as fin:
            salt = fin.read(SALT_SIZE)
            iv = fin.read(IV_SIZE)

            if log_callback:
                log_callback(f"Re-deriving 256-bit key via PBKDF2-HMAC-SHA256 ({iterations:,} iterations)...")

            key_buf = derive_key(password, salt, iterations)
            cipher = Cipher(algorithms.AES(bytes(key_buf)), modes.GCM(iv))
            decryptor = cipher.decryptor()

            if log_callback:
                log_callback("Decrypting ciphertext stream and verifying GCM authentication tag...")

            remaining = ciphertext_len
            bytes_processed = 0

            with open(tmp_path, "wb") as fout:
                while remaining > 0:
                    if cancel_check and cancel_check():
                        raise InterruptedError("Operation cancelled by user.")

                    to_read = min(chunk_size, remaining)
                    chunk = fin.read(to_read)
                    if not chunk:
                        raise EOFError("Unexpected end of encrypted container.")

                    remaining -= len(chunk)
                    bytes_processed += len(chunk)

                    plaintext_chunk = decryptor.update(chunk)
                    if plaintext_chunk:
                        fout.write(plaintext_chunk)

                    if progress_callback:
                        progress_callback(bytes_processed, ciphertext_len)

                tag = fin.read(TAG_SIZE)
                if len(tag) != TAG_SIZE:
                    raise EOFError("Missing or truncated authentication tag.")

                final_plain = decryptor.finalize_with_tag(tag)
                if final_plain:
                    fout.write(final_plain)

        os.replace(tmp_path, output_path)
        if progress_callback and ciphertext_len == 0:
            progress_callback(1, 1)

        if log_callback:
            log_callback(f"Integrity verified (GCM tag valid). Restored -> {output_path}")
        return True, None

    except InvalidTag:
        _cleanup_file(tmp_path)
        msg = "Authentication failed: incorrect master password or file has been tampered with."
        if log_callback:
            log_callback(msg)
        return False, msg
    except InterruptedError as exc:
        _cleanup_file(tmp_path)
        msg = str(exc)
        if log_callback:
            log_callback(msg)
        return False, msg
    except Exception as exc:
        _cleanup_file(tmp_path)
        msg = f"Decryption error: {exc}"
        if log_callback:
            log_callback(msg)
        return False, msg
    finally:
        _wipe_bytearray(key_buf)


def _cleanup_file(path: str) -> None:
    """Safely remove a temporary or partial output file if it exists."""
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


def evaluate_password_strength(password: str) -> Tuple[str, int, str]:
    """
    Evaluate master password strength for UI feedback.
    Returns (label, score_0_to_100, hex_color).
    """
    if not password:
        return "Empty", 0, "#64748B"

    score = 0
    if len(password) >= 8:
        score += 20
    if len(password) >= 12:
        score += 20
    if len(password) >= 16:
        score += 15
    if any(c.islower() for c in password):
        score += 10
    if any(c.isupper() for c in password):
        score += 10
    if any(c.isdigit() for c in password):
        score += 10
    if any(not c.isalnum() for c in password):
        score += 15

    score = min(100, score)
    if score < 35:
        return "Weak", score, "#EF4444"
    if score < 60:
        return "Fair", score, "#F59E0B"
    if score < 85:
        return "Strong", score, "#10B981"
    return "Very Strong", score, "#22D3EE"
