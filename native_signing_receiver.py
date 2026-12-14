import os
os.environ["MAVLINK20"] = "1"
from pymavlink import mavutil

from security_config import (
    SIGNING_KEY as secret_key,
    NATIVE_SIGNING_TEST_PORT,
)

print("=" * 70)
print("          NATIVE MAVLINK 2 SIGNING RECEIVER")
print("=" * 70)

receiver = mavutil.mavlink_connection(
    f"udpin:127.0.0.1:{NATIVE_SIGNING_TEST_PORT}"
)

receiver.setup_signing(
    secret_key,
    sign_outgoing=False
)

print("[+] Signing verification configured")
print("[*] Waiting for signed MAVLink packets...")
print("-" * 70)

while True:

    msg = receiver.recv_match(blocking=True)

    if not msg:
        continue

    print()
    print(f"Message : {msg.get_type()}")

    if msg.get_signed():
        print("Signing : SIGNATURE PRESENT")
    else:
        print("Signing : NO SIGNATURE")

    if msg.get_type() == "STATUSTEXT":
        print(f"Text    : {msg.text}")

    print("-" * 70)
