import socket
from datetime import datetime

from pymavlink import mavutil

from encryption import MAVLinkEncryptor


PORT = 14552

encryptor = MAVLinkEncryptor()

# MAVLink 2 parser
parser = mavutil.mavlink.MAVLink(None)
parser.robust_parsing = True


print("=" * 70)
print("             ENCRYPTED GATEWAY OUTPUT RECEIVER")
print("=" * 70)

print(f"[*] Listening on UDP {PORT}")
print("[*] Waiting for encrypted MAVLink traffic...")
print("-" * 70)


sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(("127.0.0.1", PORT))


while True:

    encrypted_data, address = sock.recvfrom(4096)

    try:

        # ----------------------------------------------------
        # Phase 4: AES-256-GCM decryption
        # ----------------------------------------------------

        raw_mavlink = encryptor.decrypt(encrypted_data)

        # ----------------------------------------------------
        # Parse decrypted MAVLink 2 packet
        # ----------------------------------------------------

        messages = parser.parse_buffer(raw_mavlink)

        if not messages:
            print("[!] Decrypted data was not a valid MAVLink packet")
            continue

        for msg in messages:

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
            print("            DECRYPTED MAVLINK PACKET")
            print("=" * 70)

            print(f"Timestamp   : {timestamp}")
            print(f"Message     : {message_type}")
            print(f"System ID   : {system_id}")
            print(f"Component ID: {component_id}")
            print(f"Sequence    : {sequence}")

            if message_type == "STATUSTEXT":
                print(f"Severity    : {msg.severity}")
                print(f"Text        : {msg.text}")

            elif message_type == "GLOBAL_POSITION_INT":
                print(f"Latitude    : {msg.lat / 1e7:.7f}")
                print(f"Longitude   : {msg.lon / 1e7:.7f}")
                print(
                    f"Altitude    : "
                    f"{msg.relative_alt / 1000:.2f} m"
                )

            elif message_type == "ATTITUDE":
                print(
                    f"Roll        : "
                    f"{msg.roll * 57.2958:.2f} degrees"
                )
                print(
                    f"Pitch       : "
                    f"{msg.pitch * 57.2958:.2f} degrees"
                )
                print(
                    f"Yaw         : "
                    f"{msg.yaw * 57.2958:.2f} degrees"
                )

            print("-" * 70)
            print("Encryption  : AES-256-GCM")
            print("Status      : DECRYPTED + VERIFIED + PARSED")
            print("=" * 70)

    except Exception as e:

        print()
        print("[!] Encrypted packet rejected")
        print(f"[!] Reason: {e}")
