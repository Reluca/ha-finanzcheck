"""Tests verschlüsselte Sicherung (T-013). Start: python -X utf8 -I tests/test_cryptobak.py (braucht das Paket cryptography wie Home Assistant)"""

import importlib.util
import pathlib
import sys
import unittest

base = pathlib.Path(__file__).parent.parent / "custom_components" / "finanzcheck"
spec = importlib.util.spec_from_file_location("cryptobak", base / "cryptobak.py")
cb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cb)
try:
    import cryptography  # noqa: F401
except ImportError:
    print("cryptography nicht installiert: Test übersprungen")
    sys.exit(0)
DATA = b"PK\x03\x04 fake zip content " * 50


class CryptoTests(unittest.TestCase):
    def test_roundtrip(self):
        blob = cb.encrypt(DATA, "geheimes Passwort")
        self.assertTrue(cb.is_encrypted(blob))
        self.assertNotIn(b"fake zip", blob)
        self.assertEqual(cb.decrypt(blob, "geheimes Passwort"), DATA)

    def test_wrong_password(self):
        with self.assertRaises(cb.CryptoError) as e:
            cb.decrypt(cb.encrypt(DATA, "geheimes Passwort"), "falsches Passwort")
        self.assertIn("falsch", str(e.exception))

    def test_tampered(self):
        blob = bytearray(cb.encrypt(DATA, "geheimes Passwort"))
        blob[-5] ^= 1
        with self.assertRaises(cb.CryptoError):
            cb.decrypt(bytes(blob), "geheimes Passwort")
        blob = bytearray(cb.encrypt(DATA, "geheimes Passwort"))
        blob[3] ^= 1  # Kennung verändert
        with self.assertRaises(cb.CryptoError):
            cb.decrypt(bytes(blob), "geheimes Passwort")

    def test_short_password_and_plain(self):
        with self.assertRaises(cb.CryptoError):
            cb.encrypt(DATA, "kurz")
        self.assertFalse(cb.is_encrypted(DATA))
        with self.assertRaises(cb.CryptoError):
            cb.decrypt(DATA, "geheimes Passwort")
        with self.assertRaises(cb.CryptoError):
            cb.decrypt(cb.MAGIC + b"x" * 40, "")

    def test_unique_ciphertexts(self):
        self.assertNotEqual(cb.encrypt(DATA, "geheimes Passwort"), cb.encrypt(DATA, "geheimes Passwort"))  # Salt/Nonce zufällig


if __name__ == "__main__":
    unittest.main()
