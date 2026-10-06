from pymavlink import mavutil
from datetime import datetime
import time
import socket

from auth import verify_tag
from encryption import MAVLinkEncryptor
from flood_protection import FloodProtection


INPUT_PORT = 14551
OUTPUT_PORT = 14552

encryptor = MAVLinkEncryptor()
flood_protection = FloodProtection(max_packets_per_second=200)

# Flood statistics
received_count = 0
forwarded_count = 0
dropped_count = 0

summary_time = time.monotonic()


print("=" * 70)
print("                    UAV SECURITY GATEWAY")
print("=" * 70)

print(f"[*] Listening for MAVLink on UDP {INPUT_PORT}")
print(f"[*] Sending encrypted traffic to UDP {OUTPUT_PORT}")
print("[*] Authentication: HMAC-SHA256")
print("[*] Encryption    : AES-256-GCM")
print("[*] Flood limit   : 200 packets/second")
print("-" * 70)


receiver = mavutil.mavlink_connection(
    f"udpin:127.0.0.1:{INPUT_PORT}"
)


sender = socket.socket(
    socket.AF_INET,
    socket.SOCK_DGRAM
)


print("[+] Security Gateway started")
print("[*] Authentication inspection active")
print("[*] AES-256-GCM encryption active")
print("[*] Flood protection active")
print("[*] Waiting for MAVLink traffic...")


while True:

    msg = receiver.recv_match(blocking=True)

    if not msg:
        continue

    # --------------------------------------------------------
    # Count every packet received by the gateway
    # --------------------------------------------------------

    received_count += 1

    # --------------------------------------------------------
    # Phase 5: Flood Protection
    # --------------------------------------------------------

    if not flood_protection.allow_packet():

        dropped_count += 1

        print(
            "[FLOOD PROTECTION] "
            "Packet dropped - rate limit exceeded"
        )

        # Print one-second statistics
        now = time.monotonic()

        if now - summary_time >= 1.0:

            drop_rate = (
                (dropped_count / received_count) * 100
                if received_count > 0
                else 0
            )

            print()
            print("=" * 70)
            print("                 FLOOD PROTECTION SUMMARY")
            print("=" * 70)
            print(f"Packets received : {received_count}")
            print(f"Packets forwarded: {forwarded_count}")
            print(f"Packets dropped  : {dropped_count}")
            print(f"Drop rate        : {drop_rate:.2f}%")
            print(
                "Rate limit       : "
                f"{flood_protection.max_packets_per_second} packets/second"
            )
            print("=" * 70)

            summary_time = now

        continue


    # --------------------------------------------------------
    # MAVLink Security Inspection
    # --------------------------------------------------------

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S.%f"
    )[:-3]

    message_type = msg.get_type()
    system_id = msg.get_srcSystem()
    component_id = msg.get_srcComponent()

    try:
        sequence = msg.get_seq()
    except Exception:
        sequence = "N/A"


    print()
    print("=" * 70)
    print("                 MAVLINK SECURITY INSPECTION")
    print("=" * 70)

    print(f"Timestamp   : {timestamp}")
    print(f"Message     : {message_type}")
    print(f"System ID   : {system_id}")
    print(f"Component ID: {component_id}")
    print(f"Sequence    : {sequence}")


    allowed = True


    # --------------------------------------------------------
    # Phase 3: HMAC Authentication
    # --------------------------------------------------------

    if message_type == "STATUSTEXT":

        text = msg.text

        if "|TAG:" in text:

            message, received_tag = text.rsplit(
                "|TAG:",
                1
            )

            print(f"Message Data: {message}")
            print(
                f"Auth Tag    : "
                f"{received_tag[:16]}..."
            )

            if verify_tag(
                message,
                received_tag
            ):

                print("-" * 70)
                print("Authentication: VALID")
                print("Decision      : ALLOW")

            else:

                print("-" * 70)
                print("Authentication: INVALID")
                print("Decision      : DROP")

                allowed = False

        else:

            print(f"Message Data: {text}")

            print("-" * 70)
            print("Authentication: MISSING")
            print("Decision      : DROP")

            allowed = False

    else:

        print("-" * 70)
        print("Authentication: NOT APPLIED")
        print("Decision      : ALLOW")


    # --------------------------------------------------------
    # Phase 4: AES-256-GCM Encryption
    # --------------------------------------------------------

    if allowed:

        raw_mavlink = bytes(
            msg.get_msgbuf()
        )

        encrypted_data = encryptor.encrypt(
            raw_mavlink
        )

        sender.sendto(
            encrypted_data,
            ("127.0.0.1", OUTPUT_PORT)
        )

        forwarded_count += 1

        print("Encryption    : AES-256-GCM")
        print(
            f"MAVLink size  : "
            f"{len(raw_mavlink)} bytes"
        )
        print(
            f"Encrypted size: "
            f"{len(encrypted_data)} bytes"
        )
        print("Action        : ENCRYPT + FORWARD")

    else:

        print("Encryption    : SKIPPED")
        print("Action        : DROP")


    print("=" * 70)


    # --------------------------------------------------------
    # Periodic Flood Statistics
    # --------------------------------------------------------

    now = time.monotonic()

    if now - summary_time >= 1.0:

        drop_rate = (
            (dropped_count / received_count) * 100
            if received_count > 0
            else 0
        )

        print()
        print("=" * 70)
        print("                 FLOOD PROTECTION SUMMARY")
        print("=" * 70)
        print(f"Packets received : {received_count}")
        print(f"Packets forwarded: {forwarded_count}")
        print(f"Packets dropped  : {dropped_count}")
        print(f"Drop rate        : {drop_rate:.2f}%")
        print(
            "Rate limit       : "
            f"{flood_protection.max_packets_per_second} packets/second"
        )
        print("=" * 70)

        summary_time = now
