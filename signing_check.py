from pymavlink import mavutil

print("=" * 70)
print("              MAVLINK 2 SIGNING CHECK")
print("=" * 70)

connection = mavutil.mavlink_connection(
    "udp:127.0.0.1:14550"
)

print("[*] Waiting for MAVLink traffic...")

while True:
    msg = connection.recv_match(blocking=True)

    if not msg:
        continue

    print()
    print("-" * 70)
    print(f"Message : {msg.get_type()}")

    if hasattr(msg, "signature") and msg.signature:
        print("Signing : SIGNATURE PRESENT")
        print(f"Signature data: {msg.signature}")
    else:
        print("Signing : NO SIGNATURE")

    print("-" * 70)
