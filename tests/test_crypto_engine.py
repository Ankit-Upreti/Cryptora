"""Unit tests for the Cryptora AES-256-GCM cryptographic engine."""

import os
import sys
import tempfile
import unittest
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from crypto_engine import (
    HEADER_SIZE,
    TAG_SIZE,
    decrypt_file_gcm,
    encrypt_file_gcm,
    evaluate_password_strength,
)


class TestCryptoraEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.base = Path(self.tmpdir.name)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_text_encrypt_decrypt_roundtrip(self) -> None:
        plain = self.base / "secrets.txt"
        enc = self.base / "secrets.txt.cryptora"
        dec = self.base / "secrets_restored.txt"

        payload = b"Cryptora confidential test data\nLine 2: 1234567890!@#$"
        plain.write_bytes(payload)

        ok, err = encrypt_file_gcm(str(plain), str(enc), "StrongPass!2026", iterations=10_000)
        self.assertTrue(ok, err)
        self.assertTrue(enc.exists())
        self.assertNotIn(b"Cryptora confidential", enc.read_bytes())

        ok, err = decrypt_file_gcm(str(enc), str(dec), "StrongPass!2026", iterations=10_000)
        self.assertTrue(ok, err)
        self.assertEqual(dec.read_bytes(), payload)

    def test_binary_multichunk_roundtrip(self) -> None:
        plain = self.base / "binary.bin"
        enc = self.base / "binary.bin.cryptora"
        dec = self.base / "binary_restored.bin"

        # 300 KB random binary to exercise multiple 64 KB chunks
        payload = os.urandom(300 * 1024 + 137)
        plain.write_bytes(payload)

        ok, err = encrypt_file_gcm(str(plain), str(enc), "BinaryKey#99", iterations=10_000)
        self.assertTrue(ok, err)
        self.assertEqual(enc.stat().st_size, len(payload) + HEADER_SIZE + TAG_SIZE)

        ok, err = decrypt_file_gcm(str(enc), str(dec), "BinaryKey#99", iterations=10_000)
        self.assertTrue(ok, err)
        self.assertEqual(dec.read_bytes(), payload)

    def test_wrong_password_fails_and_leaves_no_output(self) -> None:
        plain = self.base / "doc.txt"
        enc = self.base / "doc.txt.cryptora"
        dec = self.base / "doc_restored.txt"
        plain.write_bytes(b"Sensitive document")

        ok, _ = encrypt_file_gcm(str(plain), str(enc), "CorrectPassword", iterations=10_000)
        self.assertTrue(ok)

        ok, err = decrypt_file_gcm(str(enc), str(dec), "WrongPassword", iterations=10_000)
        self.assertFalse(ok)
        self.assertIn("Authentication failed", err or "")
        self.assertFalse(dec.exists())
        self.assertFalse((self.base / "doc_restored.txt.tmp").exists())

    def test_tampered_ciphertext_fails_integrity_check(self) -> None:
        plain = self.base / "img.dat"
        enc = self.base / "img.dat.cryptora"
        dec = self.base / "img_restored.dat"
        plain.write_bytes(b"A" * 1024)

        ok, _ = encrypt_file_gcm(str(plain), str(enc), "IntegrityKey!", iterations=10_000)
        self.assertTrue(ok)

        data = bytearray(enc.read_bytes())
        data[HEADER_SIZE + 5] ^= 0xFF  # flip 1 byte in ciphertext
        enc.write_bytes(bytes(data))

        ok, err = decrypt_file_gcm(str(enc), str(dec), "IntegrityKey!", iterations=10_000)
        self.assertFalse(ok)
        self.assertIn("Authentication failed", err or "")
        self.assertFalse(dec.exists())

    def test_empty_file_roundtrip(self) -> None:
        plain = self.base / "empty.txt"
        enc = self.base / "empty.txt.cryptora"
        dec = self.base / "empty_restored.txt"
        plain.write_bytes(b"")

        ok, err = encrypt_file_gcm(str(plain), str(enc), "EmptyPass", iterations=10_000)
        self.assertTrue(ok, err)

        ok, err = decrypt_file_gcm(str(enc), str(dec), "EmptyPass", iterations=10_000)
        self.assertTrue(ok, err)
        self.assertEqual(dec.read_bytes(), b"")

    def test_password_strength_levels(self) -> None:
        self.assertEqual(evaluate_password_strength("")[0], "Empty")
        self.assertEqual(evaluate_password_strength("abc")[0], "Weak")
        self.assertEqual(evaluate_password_strength("Cryptora!2026#Secure")[0], "Very Strong")


if __name__ == "__main__":
    unittest.main()
