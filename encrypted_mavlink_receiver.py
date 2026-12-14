import os
os.environ["MAVLINK20"] = "1"

import socket

from pymavlink import mavutil
from encryption import MAVLinkEncryptor
from strict_signing import enable_strict_parser
from replay_store import ReplayStore
from security_config import SIGNING_KEY, RECEIVER_REPLAY_DB_PATH


from security_config import (
    RECEIVER_BIND_HOST as HOST,
    OUTPUT_PORT as PORT,
    DASHBOARD_FEED_HOST as FEED_HOST,
    DASHBOARD_FEED_PORT as FEED_PORT,
)

encryptor = MAVLinkEncryptor()


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, PORT))

    forward_sock = socket.socket(
        socket.AF_INET, socket.SOCK_DGRAM
    )

    print("=" * 70)
    print("       SECURE MAVLINK RECEIVER")
    print("=" * 70)
    print(f"[*] Listening on UDP {PORT}")
    print(f"[*] Dashboard feed: {FEED_HOST}:{FEED_PORT}")
    print("[*] Waiting for encrypted MAVLink traffic...")
    print("-" * 70)

    replay_store = ReplayStore(RECEIVER_REPLAY_DB_PATH)

    parser = mavutil.mavlink.MAVLink(None)
    enable_strict_parser(parser, SIGNING_KEY, replay_store)

    print("[SECURITY] Independent receiver replay protection enabled")

    try:
        while True:
            encrypted_data, address = sock.recvfrom(4096)

            try:
                raw_mavlink = encryptor.decrypt(encrypted_data)

                # Authenticate one complete decrypted MAVLink frame
                messages = [
                    parser.decode(bytearray(raw_mavlink))
                ]

                if not messages:
                    print("[!] No MAVLink message parsed")
                    continue

                for msg in messages:
                    message_type = msg.get_type()

                    if message_type == "BAD_DATA":
                        continue

                    if message_type.startswith("UNKNOWN"):
                        continue

                    if not msg.get_signed():
                        print("[SECURITY] Unsigned message rejected")
                        continue

                    print("-" * 70)
                    print(f"Source      : {address}")
                    print(f"Encrypted   : {len(encrypted_data)} bytes")
                    print(f"Message     : {message_type}")
                    print(f"System ID   : {msg.get_srcSystem()}")
                    print(f"Component ID: {msg.get_srcComponent()}")

                    if message_type == "GLOBAL_POSITION_INT":
                        print(f"Latitude    : {msg.lat / 1e7:.7f}")
                        print(f"Longitude   : {msg.lon / 1e7:.7f}")
                        print(
                            f"Altitude    : "
                            f"{msg.relative_alt / 1000:.2f} m"
                        )

                    elif message_type == "ATTITUDE":
                        print(f"Roll        : {msg.roll * 57.2958:.2f}")
                        print(f"Pitch       : {msg.pitch * 57.2958:.2f}")
                        print(f"Yaw         : {msg.yaw * 57.2958:.2f}")

                    # Forward successfully parsed MAVLink frame
                    forward_sock.sendto(
                        bytes(msg.get_msgbuf()),
                        (FEED_HOST, FEED_PORT)
                    )

                    print("Status      : DECRYPTED + PARSED")
                    print("Dashboard   : FORWARDED")

            except Exception as e:
                print(f"[!] Packet rejected or processing failed: {e}")

    except KeyboardInterrupt:
        print("\n[*] Secure receiver stopped.")

    finally:
        sock.close()
        forward_sock.close()
        replay_store.close()
        print("[SECURITY] Receiver replay database closed")


if __name__ == "__main__":
    main()
