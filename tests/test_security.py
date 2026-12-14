import os
import unittest
import secrets
from unittest.mock import patch

os.environ["MAVLINK20"] = "1"

from cryptography.exceptions import InvalidTag
from encryption import MAVLinkEncryptor
from flood_protection import FloodProtection


class TestEncryption(unittest.TestCase):

    def setUp(self):
        self.key = secrets.token_bytes(32)
        self.encryptor = MAVLinkEncryptor(self.key)
        self.payload = b"UAV telemetry security test"

    def test_encryption_roundtrip(self):
        encrypted = self.encryptor.encrypt(self.payload)
        self.assertEqual(
            self.encryptor.decrypt(encrypted),
            self.payload
        )

    def test_ciphertext_tampering(self):
        encrypted = bytearray(
            self.encryptor.encrypt(self.payload)
        )
        encrypted[-1] ^= 1

        with self.assertRaises(InvalidTag):
            self.encryptor.decrypt(bytes(encrypted))

    def test_wrong_key_rejected(self):
        wrong_key = bytes([self.key[0] ^ 1]) + self.key[1:]
        wrong_encryptor = MAVLinkEncryptor(wrong_key)
        encrypted = self.encryptor.encrypt(self.payload)

        with self.assertRaises(InvalidTag):
            wrong_encryptor.decrypt(encrypted)

    def test_nonce_randomization(self):
        first = self.encryptor.encrypt(self.payload)
        second = self.encryptor.encrypt(self.payload)

        self.assertNotEqual(first[:12], second[:12])

    def test_invalid_key_length(self):
        with self.assertRaises(ValueError):
            MAVLinkEncryptor(b"invalid-key")

    def test_truncated_packet(self):
        with self.assertRaises(ValueError):
            self.encryptor.decrypt(b"short")

    def test_encryption_overhead(self):
        encrypted = self.encryptor.encrypt(self.payload)
        self.assertEqual(
            len(encrypted),
            len(self.payload) + 28
        )


class TestFloodProtection(unittest.TestCase):

    @patch("flood_protection.time.monotonic")
    def test_normal_traffic_allowed(self, clock):
        clock.return_value = 100.0
        protection = FloodProtection(200)

        for _ in range(100):
            self.assertTrue(protection.allow_packet())

        self.assertEqual(protection.allowed, 100)
        self.assertEqual(protection.dropped, 0)

    @patch("flood_protection.time.monotonic")
    def test_flood_traffic_rejected(self, clock):
        clock.return_value = 100.0
        protection = FloodProtection(200)

        for _ in range(200):
            self.assertTrue(protection.allow_packet())

        for _ in range(800):
            self.assertFalse(protection.allow_packet())

        self.assertEqual(protection.allowed, 200)
        self.assertEqual(protection.dropped, 800)

    @patch("flood_protection.time.monotonic")
    def test_rate_limit_window_reset(self, clock):
        clock.return_value = 100.0
        protection = FloodProtection(2)

        self.assertTrue(protection.allow_packet())
        self.assertTrue(protection.allow_packet())
        self.assertFalse(protection.allow_packet())

        clock.return_value = 101.0

        self.assertTrue(protection.allow_packet())
        self.assertEqual(protection.allowed, 3)
        self.assertEqual(protection.dropped, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
