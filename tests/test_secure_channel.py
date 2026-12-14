import os
import io
import time
import secrets
import unittest
import tempfile
from pathlib import Path

os.environ["MAVLINK20"] = "1"

from pymavlink import mavutil
from cryptography.exceptions import InvalidTag
from encryption import MAVLinkEncryptor
from strict_signing import enable_strict_parser
from replay_store import ReplayStore


class TestSecureChannel(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "receiver.db"

        self.signing_key = secrets.token_bytes(32)
        self.encryptor = MAVLinkEncryptor(
            secrets.token_bytes(32)
        )

        self.store = ReplayStore(self.db)
        self.initialize_parser()

    def initialize_parser(self):
        self.parser = mavutil.mavlink.MAVLink(None)

        enable_strict_parser(
            self.parser,
            self.signing_key,
            self.store
        )

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def create_packet(self, signed=True):
        buffer = io.BytesIO()

        sender = mavutil.mavlink.MAVLink(
            buffer,
            srcSystem=42,
            srcComponent=1
        )

        if signed:
            sender.signing.secret_key = self.signing_key
            sender.signing.sign_outgoing = True
            sender.signing.link_id = 1
            sender.signing.timestamp = int(
                (time.time() - 1420070400) * 100000
            )

        sender.statustext_send(6, b"SECURE_CHANNEL_TEST")

        return buffer.getvalue()

    def receive(self, encrypted):
        raw = self.encryptor.decrypt(encrypted)
        message = self.parser.decode(bytearray(raw))

        if not message.get_signed():
            raise ValueError("Unauthenticated message")

        return message

    def test_valid_encrypted_signed_packet(self):
        encrypted = self.encryptor.encrypt(
            self.create_packet()
        )

        message = self.receive(encrypted)

        self.assertTrue(message.get_signed())
        self.assertEqual(message.get_srcSystem(), 42)

    def test_encrypted_unsigned_packet_rejected(self):
        encrypted = self.encryptor.encrypt(
            self.create_packet(signed=False)
        )

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.receive(encrypted)

    def test_encrypted_tampered_packet_rejected(self):
        encrypted = bytearray(
            self.encryptor.encrypt(self.create_packet())
        )

        encrypted[-1] ^= 1

        with self.assertRaises(InvalidTag):
            self.receive(bytes(encrypted))

    def test_encrypted_replay_rejected(self):
        encrypted = self.encryptor.encrypt(
            self.create_packet()
        )

        self.receive(encrypted)

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.receive(encrypted)

    def test_reencrypted_replay_rejected(self):
        raw = self.create_packet()

        first = self.encryptor.encrypt(raw)
        second = self.encryptor.encrypt(raw)

        self.receive(first)

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.receive(second)

    def test_encrypted_replay_after_restart(self):
        encrypted = self.encryptor.encrypt(
            self.create_packet()
        )

        self.receive(encrypted)

        self.store.close()
        self.store = ReplayStore(self.db)
        self.initialize_parser()

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.receive(encrypted)

    def test_database_failure_rejects_packet(self):
        encrypted = self.encryptor.encrypt(
            self.create_packet()
        )

        self.store.close()

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.receive(encrypted)


if __name__ == "__main__":
    unittest.main(verbosity=2)
