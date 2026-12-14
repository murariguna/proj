import os
import io
import time
import secrets
import unittest

os.environ["MAVLINK20"] = "1"

from pymavlink import mavutil
from strict_signing import enable_strict_parser


class TestMAVLinkAuthentication(unittest.TestCase):

    def setUp(self):
        self.key = secrets.token_bytes(32)
        self.parser = mavutil.mavlink.MAVLink(None)
        enable_strict_parser(self.parser, self.key)

    def create_packet(self, key=None, signed=True):
        buffer = io.BytesIO()

        sender = mavutil.mavlink.MAVLink(
            buffer,
            srcSystem=42,
            srcComponent=1
        )

        if signed:
            sender.signing.secret_key = (
                self.key if key is None else key
            )
            sender.signing.sign_outgoing = True
            sender.signing.link_id = 1
            sender.signing.timestamp = int(
                (time.time() - 1420070400) * 100000
            )

        sender.statustext_send(6, b"SECURITY_TEST")

        return buffer.getvalue()

    def test_valid_signature_accepted(self):
        packet = self.create_packet()
        message = self.parser.decode(bytearray(packet))

        self.assertTrue(message.get_signed())
        self.assertEqual(message.get_srcSystem(), 42)

    def test_unsigned_packet_rejected(self):
        packet = self.create_packet(signed=False)

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.parser.decode(bytearray(packet))

    def test_wrong_signing_key_rejected(self):
        wrong_key = bytes([self.key[0] ^ 1]) + self.key[1:]
        packet = self.create_packet(key=wrong_key)

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.parser.decode(bytearray(packet))

    def test_tampered_signature_rejected(self):
        packet = bytearray(self.create_packet())
        packet[-1] ^= 1

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.parser.decode(packet)

    def test_duplicate_packet_rejected(self):
        packet = self.create_packet()

        message = self.parser.decode(bytearray(packet))
        self.assertTrue(message.get_signed())

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.parser.decode(bytearray(packet))

    def test_invalid_signature_cannot_poison_replay_state(self):
        original = self.create_packet()
        tampered = bytearray(original)
        tampered[-1] ^= 1

        with self.assertRaises(mavutil.mavlink.MAVError):
            self.parser.decode(tampered)

        self.assertEqual(
            self.parser.signing.stream_timestamps,
            {}
        )

        message = self.parser.decode(bytearray(original))
        self.assertTrue(message.get_signed())


if __name__ == "__main__":
    unittest.main(verbosity=2)
