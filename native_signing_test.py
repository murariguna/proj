import os
os.environ["MAVLINK20"] = "1"
from pymavlink import mavutil
import time

from security_config import (
    SIGNING_KEY as secret_key,
    NATIVE_SIGNING_TEST_PORT,
)

print("=" * 70)
print("             NATIVE MAVLINK 2 SIGNING TEST")
print("=" * 70)

sender = mavutil.mavlink_connection(
    f"udpout:127.0.0.1:{NATIVE_SIGNING_TEST_PORT}"
)

sender.setup_signing(
    secret_key,
    sign_outgoing=True
)

print("[+] Native pymavlink signing enabled")
print("[+] MAVLink 2 signing is being used")
print("[*] Sending signed STATUSTEXT packets...")
print("-" * 70)

for i in range(5):

    text = f"NATIVE_SIGNED_TEST_{i}"

    sender.mav.statustext_send(
        mavutil.mavlink.MAV_SEVERITY_INFO,
        text.encode()
    )

    print(f"[+] Sent: {text}")

    time.sleep(1)

print("-" * 70)
print("[+] Test completed")
