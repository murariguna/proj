import os
os.environ["MAVLINK20"] = "1"
from pymavlink import mavutil
from security_config import (
    SIGNING_KEY,
    CUSTOM_SIGNING_TEST_PORT,
    LINK_ID,
)
import time

PORT = CUSTOM_SIGNING_TEST_PORT

sender = mavutil.mavlink_connection(
    f"udpout:127.0.0.1:{PORT}"
)

sender.setup_signing(
    SIGNING_KEY,
    sign_outgoing=True,
    link_id=LINK_ID
)

print("=" * 70)
print("               SIGNED MAVLINK SENDER")
print("=" * 70)

print("[+] MAVLink version:", mavutil.mavlink.WIRE_PROTOCOL_VERSION)
print("[+] Signing enabled:", sender.mav.signing.sign_outgoing)
print("[+] Sending signed packets...")
print("-" * 70)

for i in range(5):

    text = f"SIGNED_PACKET_{i}"

    sender.mav.statustext_send(
        mavutil.mavlink.MAV_SEVERITY_INFO,
        text.encode()
    )

    print("[+] Sent:", text)

    time.sleep(1)
