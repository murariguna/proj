import hashlib
import hmac
import sqlite3
from types import MethodType


def enable_strict_signing(connection, signing_key, replay_store=None):
    """Enable strict MAVLink 2 authentication."""

    if len(signing_key) != 32:
        raise ValueError("Signing key must be 32 bytes")

    connection.setup_signing(
        signing_key,
        sign_outgoing=False,
        allow_unsigned_callback=None
    )

    enable_strict_parser(
        connection.mav, signing_key, replay_store
    )


def enable_strict_parser(parser, signing_key, replay_store=None):
    """Enable strict authentication on a standalone parser."""

    if len(signing_key) != 32:
        raise ValueError("Signing key must be 32 bytes")

    import time

    parser.signing.secret_key = signing_key
    parser.signing.sign_outgoing = False
    parser.signing.allow_unsigned_callback = None
    parser.signing.timestamp = int(
        (time.time() - 1420070400) * 100000
    )

    key_id = hashlib.sha256(signing_key).hexdigest()
    original_check = parser.check_signature

    def secure_check(self, msgbuf, srcSystem, srcComponent):
        if len(msgbuf) < 25:
            return False

        expected = hashlib.sha256(
            self.signing.secret_key + bytes(msgbuf[:-6])
        ).digest()[:6]

        received = bytes(msgbuf[-6:])

        if not hmac.compare_digest(expected, received):
            return False

        previous_streams = dict(
            self.signing.stream_timestamps
        )
        previous_timestamp = self.signing.timestamp

        def restore_state():
            self.signing.stream_timestamps.clear()
            self.signing.stream_timestamps.update(
                previous_streams
            )
            self.signing.timestamp = previous_timestamp

        if not original_check(
            msgbuf,
            srcSystem,
            srcComponent
        ):
            restore_state()
            return False

        if replay_store is not None:
            link_id = msgbuf[-13]
            timestamp = int.from_bytes(
                msgbuf[-12:-6], "little"
            )

            try:
                accepted = replay_store.accept(
                    key_id,
                    link_id,
                    srcSystem,
                    srcComponent,
                    timestamp
                )
            except sqlite3.Error as error:
                restore_state()
                print("[SECURITY] Replay database failure:", error)
                return False

            if not accepted:
                restore_state()
                return False

        return True

    parser.check_signature = MethodType(
        secure_check,
        parser
    )

    print("[SECURITY] Strict MAVLink 2 signing enabled")
    print("[SECURITY] Unsigned packets prohibited")
    print("[SECURITY] Signature checked before replay-state update")
