import socket

from pymavlink import mavutil
from encryption import MAVLinkEncryptor


INPUT_PORT = 14551
OUTPUT_PORT = 14552

encryptor = MAVLinkEncryptor()

receiver = mavutil.mavlink_connection(
    f"udpin:127.0.0.1:{INPUT_PORT}"
)

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

print("=" * 70)
print("             ENCRYPTED MAVLINK SENDER")
print("=" * 70)
print(f"[*] Reading MAVLink from UDP {INPUT_PORT}")
print(f"[*] Sending encrypted packets to UDP {OUTPUT_PORT}")
print("[*] Waiting for MAVLink traffic...")
print("-" * 70)

while True:

    msg = receiver.recv_match(blocking=True)

    if not msg:
        continue

    raw_mavlink = msg.get_msgbuf()

    encrypted = encryptor.encrypt(raw_mavlink)

    sock.sendto(
        encrypted,
        ("127.0.0.1", OUTPUT_PORT)
    )

    print(
        f"[+] {msg.get_type():20s} | "
        f"MAVLink: {len(raw_mavlink):3d} bytes | "
        f"Encrypted: {len(encrypted):3d} bytes"
    )
