from pymavlink import mavutil
import hashlib
import time

KEY_TEXT = "uav-security-demo-key"

# MAVProxy converts the passphrase to a SHA-256 key.
secret_key = hashlib.sha256(
    KEY_TEXT.encode("ascii")
).digest()

print("=" * 70)
print("             NATIVE MAVLINK 2 SIGNING TEST")
print("=" * 70)

sender = mavutil.mavlink_connection(
    "udpout:127.0.0.1:14553"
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
