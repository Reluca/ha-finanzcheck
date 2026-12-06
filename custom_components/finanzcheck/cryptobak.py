"""Passwortgeschützte Sicherung (.fcbak) des FinanzCheck-Exports (T-013).

Format: 7 Byte Kennung `FCBAK1\n`, 16 Byte Salt, 12 Byte Nonce, danach der mit AES-256-GCM verschlüsselte Export (das ZIP aus `dataexport`).
Schlüssel: scrypt (N=2^15, r=8, p=1) aus dem Passwort und dem Salt, die Kennung ist als zusätzliche authentifizierte Daten gebunden. Ein falsches
Passwort oder eine veränderte Datei wird erkannt (GCM-Prüfung), es gibt keine Teilausgabe. Das Passwort wird nirgends gespeichert; ohne Passwort
ist die Sicherung nicht lesbar. `cryptography` gehört zum Home-Assistant-Kern und steht deshalb nicht in der manifest.json."""

from __future__ import annotations

import hashlib
import os

MAGIC = b"FCBAK1\n"
SALT_LEN = 16
NONCE_LEN = 12
MIN_PASSWORD = 8
SCRYPT = {"n": 2**15, "r": 8, "p": 1, "maxmem": 128 * 1024 * 1024, "dklen": 32}


class CryptoError(ValueError):
    """Fehler mit verständlichem deutschem Text."""


def is_encrypted(raw: bytes) -> bool:
    return raw[: len(MAGIC)] == MAGIC


def _key(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, **SCRYPT)


def encrypt(data: bytes, password: str) -> bytes:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise CryptoError(f"Das Passwort muss mindestens {MIN_PASSWORD} Zeichen lang sein")
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    salt, nonce = os.urandom(SALT_LEN), os.urandom(NONCE_LEN)
    return MAGIC + salt + nonce + AESGCM(_key(password, salt)).encrypt(nonce, data, MAGIC)


def decrypt(blob: bytes, password: str) -> bytes:
    if not is_encrypted(blob) or len(blob) < len(MAGIC) + SALT_LEN + NONCE_LEN + 16:
        raise CryptoError("Das ist keine verschlüsselte FinanzCheck-Sicherung (.fcbak)")
    if not password:
        raise CryptoError("Für diese Sicherung wird ein Passwort gebraucht")
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    off = len(MAGIC)
    salt, nonce, body = blob[off : off + SALT_LEN], blob[off + SALT_LEN : off + SALT_LEN + NONCE_LEN], blob[off + SALT_LEN + NONCE_LEN :]
    try:
        return AESGCM(_key(password, salt)).decrypt(nonce, body, MAGIC)
    except InvalidTag:
        raise CryptoError("Das Passwort ist falsch oder die Datei ist beschädigt") from None
