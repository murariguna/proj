from pymavlink import mavutil
import hashlib

KEY_TEXT = "uav-security-demo-key"

secret_key = hashlib.sha256(
    KEY_TEXT.encode("ascii")
).digest()

print("=" * 70)
print("          NATIVE MAVLINK 2 SIGNING RECEIVER")
print("=" * 70)

receiver = mavutil.mavlink_connection(
    "udpin:127.0.0.1:14553"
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

    if getattr(msg, "signature", None):
        print("Signing : SIGNATURE PRESENT")
        print(f"Signature: {msg.signature}")
    else:
        print("Signing : NO SIGNATURE")

    if msg.get_type() == "STATUSTEXT":
        print(f"Text    : {msg.text}")

    print("-" * 70)
