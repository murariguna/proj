import os
os.environ["MAVLINK20"] = "1"
from pymavlink import mavutil
from security_config import (
    SIGNING_KEY,
    CUSTOM_SIGNING_TEST_PORT,
    LINK_ID,
)

PORT = CUSTOM_SIGNING_TEST_PORT

print("=" * 70)
print("             MAVLINK 2 SIGNING VERIFIER")
print("=" * 70)

receiver = mavutil.mavlink_connection(
    f"udpin:127.0.0.1:{PORT}"
)

receiver.setup_signing(
    SIGNING_KEY,
    sign_outgoing=False
)

print("[+] MAVLink 2 signing verification configured")
print("[*] Listening on UDP", PORT)
print("[*] Waiting for packets...")
print("-" * 70)

while True:

    msg = receiver.recv_match(blocking=True)

    if not msg:
        continue

    print()
    print("=" * 70)
    print("                 PACKET RECEIVED")
    print("=" * 70)

    print("Message :", msg.get_type())

    signature = msg.get_signed()

    if signature:
        print("Signing : SIGNATURE PRESENT")
        print("Status  : SIGNED PACKET RECEIVED")
    else:
        print("Signing : NO SIGNATURE")
        print("Status  : UNSIGNED PACKET")

    print("=" * 70)
