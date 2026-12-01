<div align="center">
  <img src="resources/cryptora_logo.png" alt="Cryptora Logo" width="110" />
  <h1>Cryptora</h1>
  <p><strong>Secure Local File Encryption &amp; Management Desktop Application</strong></p>
  <p>
    100% Offline &bull; AES-256-GCM Authenticated Encryption &bull; PBKDF2-HMAC-SHA256 &bull; Frosted-Glass PySide6 UI
  </p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/UI-PySide6-41CD52?logo=qt&logoColor=white" alt="PySide6" />
    <img src="https://img.shields.io/badge/Cipher-AES--256--GCM-06B6D4" alt="AES-256-GCM" />
    <img src="https://img.shields.io/badge/License-MIT-6366F1" alt="MIT License" />
  </p>
</div>

---

## Overview

**Cryptora** is a lightweight, **100% offline** desktop file encryption vault built with **Python**, **PySide6**, and the **`cryptography`** library. Designed for Windows, Linux, and macOS, it protects sensitive local files—documents, images, archives, credentials, and media—using authenticated **AES-256-GCM** encryption derived from a master password.

<div align="center">
  <img src="docs/cryptora_ui_preview.png" alt="Cryptora Desktop UI" width="820" />
</div>

---

## Key Features

- **Authenticated Encryption (`AES-256-GCM`):** Guarantees confidentiality, data integrity, and authenticity using a 256-bit key and a 128-bit GCM authentication tag.
- **OWASP-Aligned Key Derivation (`PBKDF2-HMAC-SHA256`):** Derives a unique key per file using a cryptographically random 16-byte salt and **600,000 iterations** (configurable in Settings).
- **Chunked File Streaming (`64 KB`):** Processes multi-gigabyte files smoothly with flat memory usage.
- **Non-Blocking Multithreaded UI (`QThread`):** Keeps the frosted-glass interface responsive with a live progress bar, cooperative **Cancel** support, and a timestamped Activity Console.
- **Tamper & Wrong-Password Protection:** Decrypted output is written to a `.tmp` staging file and promoted only after GCM tag verification succeeds.
- **Modern Glassmorphism UI:** Optimized for laptop and PC displays with Drag & Drop file selection, automatic `.cryptora` mode detection, real-time password strength meter, and password confirmation on encryption.
- **Zero Cloud Dependency:** All cryptographic operations and key derivation happen strictly offline on your local machine.

---

## `.cryptora` Container Format

Every encrypted file uses a standardized binary layout:

```text
+---------------+--------------+------------------------+----------------------+
| Salt (16 B)   | IV (12 B)    | Ciphertext (Variable)  | Auth Tag (16 B)      |
+---------------+--------------+------------------------+----------------------+
```

| Field | Size | Purpose |
| --- | --- | --- |
| **Salt** | 16 bytes | Unique per-file random salt for PBKDF2-HMAC-SHA256 |
| **IV (Nonce)** | 12 bytes | Standard 96-bit GCM nonce |
| **Ciphertext** | Variable | AES-256-GCM encrypted file payload (64 KB chunks) |
| **Authentication Tag** | 16 bytes | 128-bit GMAC integrity & authenticity tag |

---

## Project Structure

```text
Cryptora/
├── src/
│   ├── main.py             # Application entry point & High-DPI setup
│   ├── main_window.py      # Glassmorphism main window, drag-and-drop & controls
│   ├── theme.py            # Frosted-glass QSS stylesheet & palette
│   ├── ui_dialogs.py       # Settings & About dialogs
│   ├── workers.py          # QThread background worker & signals
│   └── crypto_engine.py    # AES-256-GCM streaming, PBKDF2, temp staging & key wiping
├── resources/
│   ├── cryptora_logo.png   # Application logo
│   └── cryptora.ico        # Multi-size Windows icon
├── tests/
│   └── test_crypto_engine.py
├── docs/
│   ├── Cryptora_Master_Showcase.pdf
│   └── cryptora_ui_preview.png
├── cryptora.spec           # PyInstaller build configuration
├── requirements.txt
└── LICENSE
```

---

## Getting Started

### Prerequisites
- Python **3.10+**

### Installation & Run
```bash
git clone https://github.com/<your-username>/Cryptora.git
cd Cryptora
pip install -r requirements.txt
python src/main.py
```

### Run Automated Tests
```bash
python -m unittest discover -s tests -v
```

### Build Standalone Windows Executable
```bash
pyinstaller cryptora.spec
```
The compiled executable will be generated inside `dist/Cryptora.exe`.

---

## Documentation

A complete project overview and technical walkthrough is available in [docs/Cryptora_Master_Showcase.pdf](docs/Cryptora_Master_Showcase.pdf).

---

## Author & License

- **Author:** Ankit Upreti (B.Tech Mini Project — 2026)
- **License:** Licensed under the [MIT License](LICENSE).
